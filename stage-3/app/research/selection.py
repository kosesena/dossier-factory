"""The selection rule and status: which of a field's candidates the field holds.

Pure functions, used by a build, by `values_at` and by the import of an earlier stage's
state. A candidate is a dict with at least `value`, `url`, `excerpt`, `provider`, `kind`
(null only when imported) and `published_at` (an RFC 3339 string or null); an executive's
also has its `title`. Other keys are kept; a field takes `true_from` from its selection.
"""

import json
from datetime import datetime

from .support import EXECUTIVE_TITLES, FIELDS

# The order of the fields wherever all seven are listed, and of a build's feed entries.
FIELD_ORDER = (*FIELDS, "executives")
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
    and the `candidates` in rank order with exactly the first marked `selected`."""
    ranked = [{**candidate, "selected": position == 0}
              for position, candidate in enumerate(sorted(candidates, key=rank_key))]
    if not ranked:
        return {"value": None, "status": "unknown", "citations": [], "candidates": [],
                "true_from": None}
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
    }


def select_executives(candidates):
    """The `executives` field: the rule run over each title's candidates. Its value lists a
    member for each title that has one, and its `true_from` is the latest of theirs, or
    null when any member's is."""
    titles = {title: select([c for c in candidates if c["title"] == title])
              for title in EXECUTIVE_TITLES}
    filled = [(title, field) for title, field in titles.items() if field["candidates"]]
    dates = [field["true_from"] for _, field in filled]
    return {
        "value": [{"title": title, "name": field["value"]} for title, field in filled] or None,
        "status": ("unknown" if not filled else
                   "contested" if any(f["status"] == "contested" for _, f in filled)
                   else "known"),
        "citations": [citation for _, field in filled for citation in field["citations"]],
        "candidates": [c for _, field in filled for c in field["candidates"]],
        "true_from": None if not dates or None in dates else max(dates),
    }


def _identity(value):
    """Two values are the same when equal as JSON values, strings without surrounding
    whitespace."""
    return value.strip() if isinstance(value, str) else value
