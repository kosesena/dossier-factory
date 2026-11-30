"""A dossier from an export of an earlier stage (stage-3 and stage-4 specs, Upgrades).

Every candidate takes the host of its URL as its origin, and no earlier stage
gathered investors.

A stage-3 export keeps its builds and their page versions: its builds are made
again by this stage's rules, and everything it recorded must come out the same.
Stage-1 and stage-2 exports record no earlier builds, so what they hold counts as
one build that completed ready at `researched_at`, with the dossier's spending,
and each candidate's page as one version of it. A stage-1 export has only each
field's citations: each cited page becomes one candidate of unrecorded kind and
publication time.
"""

from app.checks import an_array, an_object, count, filled, require, timestamp
from app.history import (VERSION_CANDIDATE_KEYS, build_effects, selection_for,
                         version_candidate)
from app.imported_fields import (STAGE1_PROVIDERS, as_json, check_page, check_pages,
                                 check_source, check_value, version)
from app.research.pages import normalised_host
from app.research.versions import utc_date
from app.state import EXECUTIVES, FIELD_NAMES, ID_LIMIT, Build, Dossier, empty_history

_STAGE2_CANDIDATE_KEYS = ("value", "url", "excerpt", "provider", "kind", "published_at",
                          "retrieved_at", "selected")
_STAGE3_FIELDS = (*FIELD_NAMES, EXECUTIVES)
_STAGE3_VERSION_KEYS = tuple(k for k in VERSION_CANDIDATE_KEYS if k != "origin")
# What each later stage added to a field and to a candidate.
_STAGE4_FIELD_KEYS = ("origins", "corroborated", "corroborated_since")
_STAGE4_CANDIDATE_KEYS = ("origin",)
_STAGE3_CANDIDATE_KEYS = ("true_from", "learned_at", *_STAGE4_CANDIDATE_KEYS)


def _origin(url: str) -> str:
    return normalised_host(url) or url


def _as_stored(result: dict, field_keys: tuple, candidate_keys: tuple) -> dict:
    """A field made now, as an earlier stage would have stored it."""
    kept = {k: v for k, v in result.items() if k not in field_keys}
    kept["candidates"] = [{k: v for k, v in c.items() if k not in candidate_keys}
                          for c in result["candidates"]]
    return kept


def _upgraded(candidate: dict) -> dict:
    try:
        true_from = utc_date(candidate["published_at"])
    except OverflowError:  # UTC puts the date outside the years a date can name
        require(False)
    return {**candidate, "true_from": true_from, "learned_at": candidate["retrieved_at"],
            "origin": _origin(candidate["url"])}


def _stage2_candidates(name: str, value: object, researched_at: str | None) -> list[dict]:
    result = an_object(value, ("value", "status", "citations", "candidates"))
    candidates = [an_object(item, _STAGE2_CANDIDATE_KEYS)
                  for item in an_array(result["candidates"])]
    for item in candidates:
        check_page(name, item)
        require(item["retrieved_at"] == researched_at)
        require(type(item["selected"]) is bool)
    upgraded = [_upgraded(item) for item in candidates]
    # The stored field must be what the selection rule makes of its candidates.
    selected = _as_stored(selection_for(name)(upgraded),
                          ("true_from", "origins", "corroborated"), _STAGE3_CANDIDATE_KEYS)
    require(as_json(result) == as_json(selected))
    return upgraded


def _stage1_candidates(name: str, value: object, researched_at: str | None) -> list[dict]:
    result = an_object(value, ("value", "status", "citations"))
    citations = an_array(result["citations"])
    if result["value"] is None:
        require(result["status"] == "unknown" and not citations)
    else:
        require(result["status"] == "known" and bool(citations) and researched_at is not None)
        check_value(name, result["value"])
    by_page = {}
    for citation in citations:
        check_source(an_object(citation, ("url", "excerpt", "provider")), STAGE1_PROVIDERS)
        by_page.setdefault(citation["url"], _upgraded({
            "value": result["value"], **citation, "kind": None, "published_at": None,
            "retrieved_at": researched_at}))
    return list(by_page.values())


def _page_versions(candidates: dict[str, list]) -> list[dict]:
    versions: dict[str, dict] = {}
    for name, found in candidates.items():
        for item in found:
            page = versions.setdefault(item["url"], {
                "url": item["url"], "true_from": item["true_from"], "candidates": []})
            page["candidates"].append(version_candidate({**item, "field": name}))
    return list(versions.values())


def _add_ready_build(dossier: Dossier, versions: list, time: str, spent_units: int) -> Build:
    fields, entries = build_effects(dossier, versions, time)
    for name, entry, _ in entries:
        dossier.history[name].append(entry)
    dossier.builds.append(Build(time, "ready", spent_units, fields, versions))
    return dossier.builds[-1]


def upgraded_dossier(value: object, from_stage1: bool) -> Dossier:
    """The dossier of one stage-1 or stage-2 record; `domain` is checked by the caller."""
    item = an_object(value, ("dossier_id", "domain", "outcome", "researched_at", "spent_units",
                             "fields"))
    require(item["outcome"] in ("ready", "failed"))
    researched_at = item["researched_at"]
    if researched_at is not None:
        timestamp(researched_at)
    read = _stage1_candidates if from_stage1 else _stage2_candidates
    stored = an_object(item["fields"], FIELD_NAMES)
    candidates = {name: read(name, stored[name], researched_at) for name in FIELD_NAMES}
    spent_units = count(item["spent_units"])
    dossier = Dossier(filled(item["dossier_id"], ID_LIMIT), item["domain"],
                      outcome=item["outcome"], history=empty_history())
    if researched_at is None:
        require(item["outcome"] == "failed" and not any(candidates.values()))
        dossier.untimed_units = spent_units
    else:
        _add_ready_build(dossier, _page_versions(candidates), researched_at, spent_units)
    return dossier


def _stage3_versions(value: object) -> list[dict]:
    versions = [version(entry, _STAGE3_FIELDS, _STAGE3_VERSION_KEYS)
                for entry in an_array(value)]
    return [{**entry, "candidates": [{**c, "origin": _origin(c["url"])}
                                     for c in entry["candidates"]]}
            for entry in versions]


def upgraded_stage3_dossier(value: object) -> Dossier:
    item = an_object(value, ("dossier_id", "domain", "outcome", "untimed_units", "builds",
                             "history"))
    require(item["outcome"] in ("ready", "failed"))
    dossier = Dossier(filled(item["dossier_id"], ID_LIMIT), item["domain"],
                      outcome=item["outcome"], history=empty_history(),
                      untimed_units=count(item["untimed_units"]))
    for entry in an_array(item["builds"]):
        record = an_object(entry, ("time", "outcome", "spent_units", "fields", "versions"))
        time, spent_units = timestamp(record["time"]), count(record["spent_units"])
        versions = _stage3_versions(record["versions"])
        if record["outcome"] == "failed":
            require(record["fields"] is None and not versions)
            dossier.builds.append(Build(time, "failed", spent_units))
            continue
        require(record["outcome"] == "ready")
        check_pages(versions)
        made = _add_ready_build(dossier, versions, time, spent_units).fields
        require(as_json(record["fields"]) == as_json({
            name: _as_stored(made[name], _STAGE4_FIELD_KEYS, _STAGE4_CANDIDATE_KEYS)
            for name in _STAGE3_FIELDS}))
    require(as_json(item["history"])
            == as_json({name: dossier.history[name] for name in _STAGE3_FIELDS}))
    if dossier.last_ready is None:
        require(dossier.outcome == "failed")
    return dossier
