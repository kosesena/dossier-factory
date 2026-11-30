"""Durable state on the container's filesystem (stage-3 spec, Restarts).

The current State lives in memory. Each change to it is written to SQLite in one
transaction before the request or build that made it is finished, so a process
killed at any moment restarts with every acknowledged change and no half of one.
Rows are the same records an export holds; a dossier with a running build is
written as it stood before that build. What that build has been charged so far is
kept in a row of its own until it finishes, so a kill loses no spending: at the
next start such a row becomes the record of an interrupted build.
"""

import json
import sqlite3
from collections.abc import Iterable
from pathlib import Path

from app.clock import Clock, parse_timestamp
from app.history import record_interrupted
from app.snapshot import (change_record, dossier_record, export_parts, idempotency_row,
                          import_document, state_document, user_record)
from app.state import Dossier, IdempotencyKey, State

Row = tuple[str, str, object]


def _claim_id(claim: IdempotencyKey) -> str:
    return json.dumps([claim.user_id, claim.method, claim.path, claim.key])


class Store:
    """Holds the current State and keeps its copy on disk."""

    def __init__(self, directory: Path, clock: Clock):
        directory.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(directory / "dossier.db", isolation_level=None)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA synchronous=FULL")
        self._db.execute("CREATE TABLE IF NOT EXISTS records "
                         "(kind TEXT, id TEXT, body TEXT NOT NULL, PRIMARY KEY (kind, id))")
        self.state = self._load(clock)
        self._settle_interrupted()

    def _load(self, clock: Clock) -> State:
        rows: dict[str, dict] = {}
        for kind, key, body in self._db.execute(
                "SELECT kind, id, body FROM records WHERE kind != 'running'"):
            rows.setdefault(kind, {})[key] = json.loads(body)
        frozen = rows.get("meta", {}).get("clock")
        if frozen is not None:
            clock.set(parse_timestamp(frozen))
        if not rows:
            return State()
        return import_document(state_document(
            users=list(rows.get("user", {}).values()),
            tokens=rows.get("token", {}),
            dossiers=list(rows.get("dossier", {}).values()),
            idempotency=list(rows.get("idempotency", {}).values()),
            changes=sorted(rows.get("change", {}).values(), key=lambda c: c["seq"])))

    def _settle_interrupted(self) -> None:
        """Turn the charges of builds that were running at the stop into build records."""
        found = self._db.execute("SELECT id, body FROM records WHERE kind = 'running'").fetchall()
        settled = []
        for domain, body in found:
            charged, dossier = json.loads(body), self.state.dossiers[domain]
            record_interrupted(dossier, charged["time"], charged["spent_units"])
            settled.append(dossier)
        if settled:
            self._write([("dossier", d.domain, dossier_record(d)) for d in settled],
                        ended=settled)

    def save_spending(self, state: State, dossier: Dossier, build_time: str) -> None:
        """Keep what the dossier's running build has been charged so far."""
        assert state is self.state
        self._write([("running", dossier.domain,
                      {"time": build_time, "spent_units": dossier.running_units})])

    def _write(self, rows: Iterable[Row], *, clear: bool = False,
               ended: Iterable[Dossier] = ()) -> None:
        self._db.execute("BEGIN IMMEDIATE")
        try:
            if clear:
                self._db.execute("DELETE FROM records WHERE kind != 'meta'")
            self._db.executemany("DELETE FROM records WHERE kind = 'running' AND id = ?",
                                 ((dossier.domain,) for dossier in ended))
            self._db.executemany(
                "INSERT OR REPLACE INTO records VALUES (?, ?, ?)",
                ((kind, key, json.dumps(body)) for kind, key, body in rows))
            self._db.execute("COMMIT")
        except BaseException:
            self._db.execute("ROLLBACK")
            raise

    def commit(self, state: State, *, users=(), tokens=(), dossiers=(), claims=(),
               changes=(), ended=()) -> None:
        """Write what was just changed in the current state, all or nothing."""
        assert state is self.state
        self._write([
            *(("user", user.user_id, user_record(user)) for user in users),
            *(("token", token, state.tokens[token]) for token in tokens),
            *(("dossier", d.domain, dossier_record(d)) for d in dossiers),
            *(("idempotency", _claim_id(c), idempotency_row(c, state.idempotency[c]))
              for c in claims),
            *(("change", str(c["seq"]), change_record(c)) for c in changes),
        ], ended=ended)

    def replace(self, state: State, clock: str | None = None) -> None:
        """Make `state` the whole state, as reset and import do; reset also sets the clock."""
        parts = export_parts(state)
        rows: list[Row] = [
            *(("user", user["user_id"], user) for user in parts["users"]),
            *(("token", token, user_id) for token, user_id in parts["tokens"].items()),
            *(("dossier", d["domain"], d) for d in parts["dossiers"]),
            *(("idempotency", _claim_id(claim), idempotency_row(claim, record))
              for claim, record in state.idempotency.items()),
            *(("change", str(c["seq"]), c) for c in parts["changes"]),
        ]
        if clock is not None:
            rows.append(("meta", "clock", clock))
        self._write(rows, clear=True)
        self.state = state

    def save_clock(self, clock: str) -> None:
        self._write([("meta", "clock", clock)])
