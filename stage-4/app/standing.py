"""`corroborated_since` (stage-4 spec, Origins): since when a value has had two or
more standing origins.

A selected value, or a member of `executives` or `investors`, holds from one ready
build through the later ones for as long as each has it. Its standing origins are
the origins of every candidate of it that any of those builds gathered.
"""

from app.state import EXECUTIVES, INVESTORS, Dossier


def _holdings(name: str, result: dict) -> list:
    """What a field holds: its selected value, or each of its members."""
    value = result["value"]
    if value is None:
        return []
    if name == EXECUTIVES:
        return [(member["title"], member["name"]) for member in value]
    return list(value) if name == INVESTORS else [value]


def _supports(name: str, candidate: dict, holding: object) -> bool:
    if name == EXECUTIVES:
        return (candidate["title"], candidate["value"]) == holding
    return candidate["value"] == holding


def corroborated_since(dossier: Dossier, name: str, result: dict, time: str) -> str | None:
    """For the field a ready build at `time` makes after the dossier's earlier builds:
    the time of the earliest build after which each thing it holds now has had two
    standing origins, or None while one of them has fewer."""
    ready = [(b.time, b.fields[name]) for b in dossier.builds if b.outcome == "ready"]
    ready.append((time, result))
    reached = []
    for holding in _holdings(name, result):
        first = len(ready) - 1
        while first and holding in _holdings(name, ready[first - 1][1]):
            first -= 1
        origins: set[str] = set()
        for order in range(first, len(ready)):
            origins.update(c["origin"] for c in ready[order][1]["candidates"]
                           if _supports(name, c, holding))
            if len(origins) >= 2:
                reached.append(order)
                break
        else:
            return None
    # The last of them to get there, in build order, completes the field.
    return ready[max(reached)][0] if reached else None
