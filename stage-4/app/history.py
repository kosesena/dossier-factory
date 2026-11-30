"""What a finished build adds to a dossier, and the questions asked about the past.

A ready build's fields are made from the page versions it gathered. Its record,
the history entries and the feed entries are added together, without awaiting.
"""

from datetime import datetime

from app.clock import parse_timestamp
from app.origins import recorded_origin
from app.research.changes import entry_type
from app.research.selection import select, select_executives, select_investors
from app.standing import corroborated_since
from app.state import ALL_FIELDS, EXECUTIVES, INVESTORS, Build, Dossier, State

VERSION_CANDIDATE_KEYS = ("field", "value", "url", "excerpt", "provider", "kind",
                          "published_at", "true_from", "origin")
_SELECTIONS = {EXECUTIVES: select_executives, INVESTORS: select_investors}


def selection_for(name: str):
    return _SELECTIONS.get(name, select)


def identity(name: str, candidate: dict) -> tuple:
    """What makes a later build's candidate one this service already had."""
    return (name, candidate.get("title"), candidate["value"], candidate["url"],
            candidate["provider"])


def _first_learned(dossier: Dossier) -> dict:
    learned = {}
    for build in dossier.builds:
        for name, result in (build.fields or {}).items():
            for candidate in result["candidates"]:
                learned.setdefault(identity(name, candidate), candidate["learned_at"])
    return learned


def version_candidate(candidate: dict) -> dict:
    """The parts of a candidate that a page version keeps."""
    keys = VERSION_CANDIDATE_KEYS + (("title",) if candidate["field"] == EXECUTIVES else ())
    return {key: candidate[key] for key in keys}


def _fields(dossier: Dossier, versions: list, time: str) -> dict:
    learned = _first_learned(dossier)
    gathered = {name: [] for name in ALL_FIELDS}
    for version in versions:
        for candidate in version["candidates"]:
            entry = dict(candidate)
            name = entry.pop("field")
            gathered[name].append({**entry, "retrieved_at": time,
                                   "learned_at": learned.get(identity(name, entry), time)})
    return {name: selection_for(name)(gathered[name]) for name in ALL_FIELDS}


def history_entry(kind: str, result: dict, learned_at: str) -> dict:
    return {"type": kind, "value": result["value"], "true_from": result["true_from"],
            "learned_at": learned_at, "citations": result["citations"]}


def record_failure(dossier: Dossier, time: str, spent_units: int) -> None:
    """A build that leaves the fields as they were; only its spending is kept."""
    dossier.builds.append(Build(time, "failed", spent_units))
    dossier.outcome = "failed"


def build_effects(dossier: Dossier, versions: list, time: str) -> tuple[dict, list]:
    """What a ready build at `time` makes of the page versions it gathered, after the
    dossier's earlier builds: its fields, and for each field that gets a history entry,
    `(name, entry, value before)` in the order the feed numbers them. Changes nothing;
    a build records this, and import replays it to check what an export claims.
    """
    fields = _fields(dossier, versions, time)
    previous = None if dossier.last_ready is None else dossier.fields
    entries = []
    for name in ALL_FIELDS:
        result = fields[name]
        kind = entry_type(name, None if previous is None else previous[name], result,
                          first_ready=previous is None)
        if result["value"] is None:
            result["learned_at"] = None
        elif previous is not None and kind is None:
            result["learned_at"] = previous[name]["learned_at"]
        else:
            result["learned_at"] = time
        result["corroborated_since"] = corroborated_since(dossier, name, result, time)
        if kind is not None:
            before = None if previous is None else previous[name]["value"]
            entries.append((name, history_entry(kind, result, time), before))
    return fields, entries


def feed_entry(domain: str, name: str, entry: dict, before: object) -> dict | None:
    """The feed's entry, still unnumbered, for a history entry; none for an initial one."""
    if entry["type"] == "initial":
        return None
    return {"domain": domain, "field": name, "type": entry["type"], "from": before,
            "to": entry["value"], "true_from": entry["true_from"],
            "learned_at": entry["learned_at"]}


def record_ready(state: State, dossier: Dossier, time: str, spent_units: int,
                 gathered: list) -> list[dict]:
    """Add a completed build and return the feed entries it adds."""
    versions = [{"url": version["url"], "true_from": version["true_from"],
                 "candidates": [version_candidate(
                     {**c, "origin": recorded_origin(c["origin"], c["url"])})
                     for c in version["candidates"]]}
                for version in gathered]
    fields, entries = build_effects(dossier, versions, time)
    added = []
    for name, entry, before in entries:
        dossier.history[name].append(entry)
        change = feed_entry(dossier.domain, name, entry, before)
        if change is not None:
            seq = (state.changes[-1]["seq"] if state.changes else 0) + 1
            added.append({"seq": seq, **change})
            state.changes.append(added[-1])
    dossier.builds.append(Build(time, "ready", spent_units, fields, versions))
    dossier.outcome = "ready"
    return added


def _known_at(dossier: Dossier, moment: datetime) -> list[Build]:
    """The builds whose time is at or before `moment`, in build order."""
    return [b for b in dossier.builds if parse_timestamp(b.time) <= moment]


def snapshot_at(dossier: Dossier, moment: datetime) -> tuple[Build, int] | None:
    """The latest ready build at `moment`, and what had been spent by then.

    Of ready builds with the same time, the last in build order is the latest.
    """
    known = _known_at(dossier, moment)
    ready = [(parse_timestamp(b.time), order, b) for order, b in enumerate(known)
             if b.outcome == "ready"]
    if not ready:
        return None
    return max(ready, key=lambda item: item[:2])[2], sum(b.spent_units for b in known)


def versions_at(dossier: Dossier, moment: datetime) -> list | None:
    """Every page version known at `moment`, in build order; None before the first."""
    ready = [b for b in _known_at(dossier, moment) if b.outcome == "ready"]
    return [version for b in ready for version in b.versions] if ready else None
