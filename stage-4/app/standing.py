"""`corroborated_since` (stage-4 spec, Origins; D4-6): since when a value has had two
or more standing origins.

A selected value, or a member of `executives` or `investors`, is held from one ready
build through the later ones for as long as each has it. Its standing origins are
the origins of every candidate of it that any of those builds gathered.
"""

from app.research.selection import member_origins
from app.state import Dossier


def _origins(name: str, value: object, candidates: list) -> dict:
    """The origins among `candidates` of each member of `value`; a field with a single
    value has that value as its one member."""
    return {} if value is None else member_origins(name, value, candidates)


def corroborated_since(dossier: Dossier, name: str, result: dict, time: str) -> str | None:
    """For the field a ready build at `time` makes after the dossier's earlier builds:
    the time of the earliest build after which each member it has now has had two
    standing origins, or None while one of them has fewer."""
    ready = [(b.time, b.fields[name]) for b in dossier.builds if b.outcome == "ready"]
    ready.append((time, result))
    reached = []
    for member in _origins(name, result["value"], []):
        first = len(ready) - 1
        while first and member in _origins(name, ready[first - 1][1]["value"], []):
            first -= 1
        origins: set[str] = set()
        for order in range(first, len(ready)):
            origins |= _origins(name, result["value"], ready[order][1]["candidates"])[member]
            if len(origins) >= 2:
                reached.append(order)
                break
        else:
            return None
    # The last of the members to get there, in build order, completes the field.
    return ready[max(reached)][0] if reached else None
