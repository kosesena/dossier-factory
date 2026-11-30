"""The selection rule and status: which of a field's candidates the field holds.

Pure functions, used by a build and by the import of an earlier stage's state. A candidate
is a dict with at least `value`, `url`, `excerpt`, `provider`, `kind` (null only when
imported) and `published_at` (an RFC 3339 string or null). Other keys are kept.
"""

import json
from datetime import datetime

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
    """A field from one field's candidates: `value`, `status`, `citations`, and the
    `candidates` in rank order with exactly the first marked `selected`."""
    ranked = [{**candidate, "selected": position == 0}
              for position, candidate in enumerate(sorted(candidates, key=rank_key))]
    if not ranked:
        return {"value": None, "status": "unknown", "citations": [], "candidates": []}
    chosen = ranked[0]["value"]
    distinct = {_identity(candidate["value"]) for candidate in ranked}
    return {
        "value": chosen,
        "status": "known" if len(distinct) == 1 else "contested",
        "citations": [{key: candidate[key] for key in ("url", "excerpt", "provider")}
                      for candidate in ranked
                      if _identity(candidate["value"]) == _identity(chosen)],
        "candidates": ranked,
    }


def _identity(value):
    """Two values are the same when equal as JSON values, strings without surrounding
    whitespace."""
    return value.strip() if isinstance(value, str) else value
