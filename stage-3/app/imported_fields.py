"""The values, candidates and page versions found in an export.

Only candidates a build could have gathered are accepted. Import makes the fields
of this stage's builds again from their page versions (`snapshot.py`);
`upgrade.py` reads the fields of earlier stages with these value rules.
"""

import json

from app.checks import an_array, an_object, count, filled, require, text, timestamp
from app.clock import is_date, parse_timestamp
from app.history import VERSION_CANDIDATE_KEYS
from app.state import EXECUTIVE_TITLES, EXECUTIVES, HEADCOUNT_RANGES

EXCERPT_LIMIT = 500
PROVIDERS = ("nimble", "tavily", "kernel", "browserbase")
STAGE1_PROVIDERS = ("nimble", "tavily")
_KINDS = ("own", "filing", "news", "aggregator", None)


def as_json(value: object) -> str:
    """Compares JSON values exactly: Python alone holds 1, 1.0 and true to be equal."""
    return json.dumps(value, sort_keys=True)


def person(value: object) -> None:
    require(filled(value) == value.strip())


def check_value(name: str, value: object) -> None:
    """The value domains of stage-1 spec §4 and Appendix A.4, and of executives."""
    if name == "founded_year":
        require(1800 <= count(value) <= 2099)
    elif name == "funding_total":
        count(value)
    elif name == "headcount_range":
        require(value in HEADCOUNT_RANGES)
    elif name == EXECUTIVES:
        members = [an_object(member, ("title", "name")) for member in an_array(value)]
        titles = [member["title"] for member in members]
        require(bool(titles) and titles == [t for t in EXECUTIVE_TITLES if t in titles])
        for member in members:
            person(member["name"])
    else:
        person(value)


def check_source(item: dict, providers: tuple[str, ...] = PROVIDERS) -> None:
    filled(item["url"])
    filled(item["excerpt"], EXCERPT_LIMIT)
    require(item["provider"] in providers)


def check_date(value: object) -> None:
    require(value is None or is_date(text(value)))


def check_page(name: str, item: dict) -> None:
    """What a candidate says about itself, wherever it is stored."""
    if name == EXECUTIVES:
        require(item["title"] in EXECUTIVE_TITLES)
        person(item["value"])
    else:
        check_value(name, item["value"])
    check_source(item)
    require(item["kind"] in _KINDS)
    # Only a candidate upgraded from stage 1 has no kind.
    require(item["kind"] is not None or item["provider"] in STAGE1_PROVIDERS)
    if item["published_at"] is not None:
        # As a build writes it; the selection rule reads no other spelling.
        require(parse_timestamp(timestamp(item["published_at"])).isoformat()
                == item["published_at"])


def _titled(name: str, keys: tuple[str, ...]) -> tuple[str, ...]:
    return (*keys, "title") if name == EXECUTIVES else keys


def check_unique(candidates: list[dict]) -> None:
    """One candidate per title, value and page."""
    keys = {(c.get("title"), c["value"], c["url"]) for c in candidates}
    require(len(keys) == len(candidates))


def version(value: object) -> dict:
    item = an_object(value, ("url", "true_from", "candidates"))
    filled(item["url"])
    check_date(item["true_from"])
    for candidate in an_array(item["candidates"]):
        require(isinstance(candidate, dict) and "field" in candidate)
        name = candidate["field"]
        require(isinstance(name, str))
        an_object(candidate, _titled(name, VERSION_CANDIDATE_KEYS))
        check_page(name, candidate)
        check_date(candidate["true_from"])
        require(candidate["url"] == item["url"])
    return item
