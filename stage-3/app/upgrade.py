"""A dossier from a stage-1 or stage-2 export (stage-3 spec, Upgrades).

Neither export records its earlier builds, so what it holds counts as one build
that completed ready at `researched_at`, with the dossier's spending, and each
candidate's page as one version of it. A stage-1 export has only each field's
citations: each cited page becomes one candidate of unrecorded kind and
publication time.
"""

from app.checks import an_array, an_object, count, filled, require, timestamp
from app.history import history_entry, selection_for
from app.imported_fields import (STAGE1_PROVIDERS, as_json, check_page, check_source,
                                 check_unique, check_value)
from app.research.versions import utc_date
from app.state import (EXECUTIVES, FIELD_NAMES, ID_LIMIT, Build, Dossier, empty_history,
                       unknown_fields)

_STAGE2_CANDIDATE_KEYS = ("value", "url", "excerpt", "provider", "kind", "published_at",
                          "retrieved_at", "selected")
# What stage 3 added to a candidate.
_ADDED = ("true_from", "learned_at")


def _upgraded(candidate: dict) -> dict:
    try:
        true_from = utc_date(candidate["published_at"])
    except OverflowError:  # UTC puts the date outside the years a date can name
        require(False)
    return {**candidate, "true_from": true_from, "learned_at": candidate["retrieved_at"]}


def _stage2_candidates(name: str, value: object, researched_at: str | None) -> list[dict]:
    result = an_object(value, ("value", "status", "citations", "candidates"))
    candidates = [an_object(item, _STAGE2_CANDIDATE_KEYS)
                  for item in an_array(result["candidates"])]
    for item in candidates:
        check_page(name, item)
        require(item["retrieved_at"] == researched_at)
        require(type(item["selected"]) is bool)
    check_unique(candidates)
    upgraded = [_upgraded(item) for item in candidates]
    # The stored field must be what the selection rule makes of its candidates.
    selected = selection_for(name)(upgraded)
    del selected["true_from"]
    selected["candidates"] = [{k: v for k, v in c.items() if k not in _ADDED}
                              for c in selected["candidates"]]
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


def _one_build(candidates: dict[str, list], researched_at: str, spent_units: int,
               history: dict) -> Build:
    fields = unknown_fields()
    versions: dict[str, dict] = {}
    for name, found in candidates.items():
        result = fields[name] = selection_for(name)(found)
        result["learned_at"] = None if result["value"] is None else researched_at
        if result["value"] is not None:
            history[name].append(history_entry("initial", result, researched_at))
        for item in found:
            page = versions.setdefault(item["url"], {
                "url": item["url"], "true_from": item["true_from"], "candidates": []})
            page["candidates"].append({"field": name, **{
                k: v for k, v in item.items()
                if k not in ("retrieved_at", "learned_at", "selected")}})
    return Build(researched_at, "ready", spent_units, fields, list(versions.values()))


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
    # Earlier stages gathered no executives.
    candidates[EXECUTIVES] = []
    spent_units = count(item["spent_units"])
    history = empty_history()
    builds = []
    if researched_at is None:
        require(item["outcome"] == "failed" and not any(candidates.values()))
    else:
        builds.append(_one_build(candidates, researched_at, spent_units, history))
    return Dossier(
        dossier_id=filled(item["dossier_id"], ID_LIMIT), domain=item["domain"],
        outcome=item["outcome"], builds=builds, history=history,
        untimed_units=spent_units if researched_at is None else 0)
