"""Durable state on the container's filesystem (stage-3 spec, Restarts).

The current State lives in memory. Each change to it is written to SQLite in one
transaction before the request or build that made it is finished, so a process
killed at any moment restarts with every acknowledged change and no half of one.
Rows are the same records an export holds; a dossier with a running build, and its
batch, are written as they stood before that build. Each running build has a row of
its own, written when it starts, holding its batch and what it has reserved or been
charged. So a kill loses no spending and no budget: at the next start such a build
is recorded as failed with those units, in its dossier and its batch.
"""

import json
import sqlite3
from collections.abc import Iterable
from pathlib import Path

from app.clock import Clock, parse_timestamp
from app.history import record_failure
from app.snapshot import (batch_record, change_record, dossier_record, export_parts,
                          idempotency_row, import_document, state_document, user_record)
from app.state import Batch, Dossier, IdempotencyKey, State

Row = tuple[str, str, object]


def _claim_id(claim: IdempotencyKey) -> str:
    return json.dumps([claim.user_id, claim.method, claim.path, claim.key])


def _running_row(domain: str, build_time: str, spent_units: int,
                 batch_id: str | None) -> Row:
    return "running", domain, {"time": build_time, "spent_units": spent_units,
                               "batch_id": batch_id}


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
            changes=sorted(rows.get("change", {}).values(), key=lambda c: c["seq"]),
            batches=list(rows.get("batch", {}).values())))

    def _settle_interrupted(self) -> None:
        """End, as failed, every build that was running when the process stopped."""
        found = self._db.execute("SELECT id, body FROM records WHERE kind = 'running'").fetchall()
        ended, batches = [], {}
        for domain, body in found:
            running, dossier = json.loads(body), self.state.dossiers[domain]
            record_failure(dossier, running["time"], running["spent_units"])
            ended.append(dossier)
            if running["batch_id"] is not None:
                batch = batches[running["batch_id"]] = self.state.batches[running["batch_id"]]
                batch.spent_units += running["spent_units"]
                batch.end_build(domain)
        if ended:
            self._write([*(("dossier", d.domain, dossier_record(d)) for d in ended),
                         *(("batch", b.batch_id, batch_record(b)) for b in batches.values())],
                        ended=ended)

    def save_spending(self, state: State, dossier: Dossier, build_time: str,
                      batch: Batch | None) -> None:
        """Keep what a running build has reserved or been charged."""
        assert state is self.state
        self._write([_running_row(dossier.domain, build_time, dossier.running_units,
                                  None if batch is None else batch.batch_id)])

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
               changes=(), batches=(), started=(), ended=()) -> None:
        """Write what was just changed in the current state, all or nothing."""
        assert state is self.state
        self._write([
            *(("user", user.user_id, user_record(user)) for user in users),
            *(("token", token, state.tokens[token]) for token in tokens),
            *(("dossier", d.domain, dossier_record(d)) for d in dossiers),
            *(("idempotency", _claim_id(c), idempotency_row(c, state.idempotency[c]))
              for c in claims),
            *(("change", str(c["seq"]), change_record(c)) for c in changes),
            *(("batch", b.batch_id, batch_record(b)) for b in batches),
            *(_running_row(domain, build_time, 0, batch_id)
              for domain, build_time, batch_id in started),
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
            *(("batch", b["batch_id"], b) for b in parts["batches"]),
        ]
        if clock is not None:
            rows.append(("meta", "clock", clock))
        self._write(rows, clear=True)
        self.state = state

    def save_clock(self, clock: str) -> None:
        self._write([("meta", "clock", clock)])
