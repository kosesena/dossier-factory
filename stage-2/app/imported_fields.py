"""A dossier field as found in an export: of this stage, or of stage 1.

A stage-2 field must hold candidates a build could have gathered and equal what
the selection rule makes of them. A stage-1 export recorded only the citations of each field's value, so each cited
page becomes one candidate of unrecorded kind and publication time.
"""

import json

from app.checks import an_array, an_object, count, filled, require, timestamp
from app.clock import parse_timestamp
from app.research.selection import select
from app.state import HEADCOUNT_RANGES

_EXCERPT_LIMIT = 500
_PROVIDERS = ("nimble", "tavily", "kernel", "browserbase")
_STAGE1_PROVIDERS = ("nimble", "tavily")
_KINDS = ("own", "filing", "news", "aggregator", None)
_CANDIDATE_KEYS = ("value", "url", "excerpt", "provider", "kind", "published_at", "retrieved_at",
                   "selected")


def _value(name: str, value: object) -> None:
    """The value domains of stage-1 spec §4 and the year range of Appendix A.4."""
    if name == "founded_year":
        require(1800 <= count(value) <= 2099)
    elif name == "funding_total":
        count(value)
    elif name == "headcount_range":
        require(value in HEADCOUNT_RANGES)
    else:
        require(filled(value) == value.strip())


def _source(item: dict, providers: tuple[str, ...]) -> None:
    filled(item["url"])
    filled(item["excerpt"], _EXCERPT_LIMIT)
    require(item["provider"] in providers)


def _published(value: object) -> None:
    """As a build writes it; the selection rule reads no other spelling."""
    require(parse_timestamp(timestamp(value)).isoformat() == value)


def _candidate(name: str, value: object) -> dict:
    item = an_object(value, _CANDIDATE_KEYS)
    _value(name, item["value"])
    _source(item, _PROVIDERS)
    require(item["kind"] in _KINDS)
    # Only a candidate upgraded from stage 1 has no kind.
    require(item["kind"] is not None or item["provider"] in _STAGE1_PROVIDERS)
    if item["published_at"] is not None:
        _published(item["published_at"])
    timestamp(item["retrieved_at"])
    require(type(item["selected"]) is bool)
    return item


def _as_json(value: object) -> str:
    """Compares JSON values exactly: Python alone holds 1, 1.0 and true to be equal."""
    return json.dumps(value, sort_keys=True)


def stage2_field(name: str, value: object, researched_at: str | None) -> dict:
    result = an_object(value, ("value", "status", "citations", "candidates"))
    candidates = [_candidate(name, item) for item in an_array(result["candidates"])]
    # One candidate per value and page, all gathered by the last build that completed.
    require(len({(item["value"], item["url"]) for item in candidates}) == len(candidates))
    require(all(item["retrieved_at"] == researched_at for item in candidates))
    require(_as_json(result) == _as_json(select(candidates)))
    return result


def stage1_field(name: str, value: object, researched_at: str | None) -> dict:
    result = an_object(value, ("value", "status", "citations"))
    citations = an_array(result["citations"])
    if result["value"] is None:
        require(result["status"] == "unknown" and not citations)
    else:
        require(result["status"] == "known" and bool(citations) and researched_at is not None)
        _value(name, result["value"])
    by_page = {}
    for citation in citations:
        _source(an_object(citation, ("url", "excerpt", "provider")), _STAGE1_PROVIDERS)
        by_page.setdefault(citation["url"], {
            "value": result["value"], **citation, "kind": None, "published_at": None,
            "retrieved_at": researched_at})
    return select(list(by_page.values()))
