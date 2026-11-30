"""The selection rule and status: which of a field's candidates the field holds.

Pure functions, used by a build, by `values_at` and by the import of an earlier stage's
state. A candidate is a dict with at least `value`, `url`, `excerpt`, `provider`, `origin`,
`kind` (null only when imported) and `published_at` (an RFC 3339 string or null); an
executive's also has its `title`. Other keys are kept; a field takes `true_from` from its
selection.
"""

import json
from datetime import datetime

from .support import EXECUTIVE_TITLES, FIELDS

# The order of the fields wherever all eight are listed, and of a build's feed entries.
FIELD_ORDER = (*FIELDS, "executives", "investors")
# One candidate of such a kind makes an investor a member; otherwise it takes two origins.
FIRST_HAND_KINDS = ("own", "filing")
AUTHORITY = {"own": 0, "filing": 0, "news": 1, "aggregator": 2}
UNRECORDED_KIND = "aggregator"          # an imported candidate has its authority
PROVIDER_ORDER = ("nimble", "tavily", "kernel", "browserbase")


def rank_key(candidate):
    """Sorts a field's candidates highest first: authority, then the later publication
    time (none ranks last), then URL, provider and value, each ascending. The whole
    candidate settles anything the rule leaves equal, so input order never matters."""
    published = candidate["published_at"]
    value = candidate["value"]
    return (
        AUTHORITY[candidate["kind"] or UNRECORDED_KIND],
        published is None,
        -datetime.fromisoformat(published).timestamp() if published else 0.0,
        candidate["url"],
        PROVIDER_ORDER.index(candidate["provider"]),
        _identity(value),
        json.dumps({k: v for k, v in candidate.items() if k != "selected"}, sort_keys=True),
    )


def select(candidates):
    """A field from one field's candidates: `value`, `status`, `citations`, `true_from`,
    `origins`, `corroborated`, and the `candidates` in rank order with exactly the first
    marked `selected`."""
    ranked = [{**candidate, "selected": position == 0}
              for position, candidate in enumerate(sorted(candidates, key=rank_key))]
    if not ranked:
        return {"value": None, "status": "unknown", "citations": [], "candidates": [],
                "true_from": None, **_corroboration("", None, [])}
    chosen = ranked[0]["value"]
    distinct = {_identity(candidate["value"]) for candidate in ranked}
    return {
        "value": chosen,
        "status": "known" if len(distinct) == 1 else "contested",
        "citations": [{key: candidate[key] for key in ("url", "excerpt", "provider")}
                      for candidate in ranked
                      if _identity(candidate["value"]) == _identity(chosen)],
        "candidates": ranked,
        "true_from": ranked[0].get("true_from"),
        **_corroboration("", chosen, ranked),
    }


def select_executives(candidates):
    """The `executives` field: the rule run over each title's candidates. Its value lists a
    member for each title that has one, and its `true_from` is the latest of theirs, or
    null when any member's is."""
    titles = {title: select([c for c in candidates if c["title"] == title])
              for title in EXECUTIVE_TITLES}
    filled = [(title, field) for title, field in titles.items() if field["candidates"]]
    dates = [field["true_from"] for _, field in filled]
    value = [{"title": title, "name": field["value"]} for title, field in filled] or None
    ranked = [c for _, field in filled for c in field["candidates"]]
    return {
        "value": value,
        "status": ("unknown" if not filled else
                   "contested" if any(f["status"] == "contested" for _, f in filled)
                   else "known"),
        "citations": [citation for _, field in filled for citation in field["citations"]],
        "candidates": ranked,
        "true_from": None if not dates or None in dates else max(dates),
        **_corroboration("executives", value, ranked),
    }


def select_investors(candidates):
    """The `investors` field, in place of the selection rule: the names that a first-hand
    page states, or that two origins do. A member's `true_from` is the earliest of its
    candidates'; the field's is the latest of its members', or null when any is null."""
    ranked = sorted(candidates, key=rank_key)
    named = {}
    for candidate in ranked:
        named.setdefault(_identity(candidate["value"]), []).append(candidate)
    members = sorted(
        name for name, group in named.items()
        if any(c["kind"] in FIRST_HAND_KINDS for c in group)
        or len({c["origin"] for c in group}) > 1)
    ranked = [{**c, "selected": _identity(c["value"]) in members} for c in ranked]
    dates = [member_true_from(named[name]) for name in members]
    return {
        "value": members or None,
        "status": "known" if members else "unknown",
        "citations": [{key: c[key] for key in ("url", "excerpt", "provider")}
                      for name in members for c in named[name]],
        "candidates": ranked,
        "true_from": None if not dates or None in dates else max(dates),
        **_corroboration("investors", members or None, ranked),
    }


def member_true_from(candidates):
    """The earliest date among one investor's candidates, or None when none has one."""
    return min((c["true_from"] for c in candidates if c.get("true_from")), default=None)


def member_origins(name, value, candidates):
    """The origins, among `candidates`, of each member of a field's `value`: the value
    itself for one of the six fields (`name` is the field), each (title, name) of
    `executives`, each name of `investors`."""
    if value is None:
        return {}
    if name == "executives":
        members = [(m["title"], _identity(m["name"])) for m in value]
        member_of = lambda c: (c["title"], _identity(c["value"]))
    else:
        members = [_identity(v) for v in (value if name == "investors" else [value])]
        member_of = lambda c: _identity(c["value"])
    found = {member: set() for member in members}
    for candidate in candidates:
        if member_of(candidate) in found:
            found[member_of(candidate)].add(candidate["origin"])
    return found


def _corroboration(name, value, candidates):
    """A field's `origins`, and whether every member has two or more."""
    by_member = member_origins(name, value, candidates)
    return {"origins": sorted(set().union(*by_member.values())),
            "corroborated": bool(by_member) and all(len(o) > 1 for o in by_member.values())}


def _identity(value):
    """Two values are the same when equal as JSON values, strings without surrounding
    whitespace."""
    return value.strip() if isinstance(value, str) else value
