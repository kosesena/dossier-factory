"""Dossier endpoints (spec §8)."""

from datetime import datetime

from starlette.requests import Request
from starlette.responses import Response

from app.api import pages
from app.api.idempotency import idempotency_key, run_once
from app.api.session import authenticate
from app.clock import is_date, parse_timestamp
from app.domains import normalise_domain
from app.errors import JsonResponse, invalid, not_found
from app.history import snapshot_at, versions_at
from app.requests import query_integer, raw_query_value, read_json_object, string_field
from app.research.versions import values_at
from app.state import Dossier, State, new_id


def _handle(dossier: Dossier) -> dict:
    return {"dossier_id": dossier.dossier_id, "domain": dossier.domain, "state": dossier.state}


def _find(state: State, domain: str) -> Dossier:
    dossier = state.dossiers.get(normalise_domain(domain))
    if dossier is None:
        raise not_found()
    return dossier


async def create(request: Request) -> JsonResponse:
    authenticate(request)
    key = idempotency_key(request)
    body = await read_json_object(request)
    state, user = authenticate(request)

    def operation() -> tuple[int, dict, dict]:
        domain = normalise_domain(string_field(body, "domain"))
        dossier = state.dossiers.get(domain)
        if dossier is not None:
            return 200, _handle(dossier), {}
        dossier = state.dossiers[domain] = Dossier(new_id("d"), domain)
        started = request.app.state.builds.start(
            state, dossier, request.app.state.clock.timestamp())
        return 202, _handle(dossier), {"dossiers": [dossier], "started": started}

    meaningful = {"domain": body["domain"]} if "domain" in body else {}
    return run_once(request, state, user, key, meaningful, operation)


async def refresh(request: Request) -> JsonResponse:
    state, user = authenticate(request)
    key = idempotency_key(request)

    def operation() -> tuple[int, dict, dict]:
        dossier = _find(state, request.path_params["domain"])
        started = request.app.state.builds.start(
            state, dossier, request.app.state.clock.timestamp())
        return 202, _handle(dossier), {"started": started}

    return run_once(request, state, user, key, {}, operation)


def _moment(text: str) -> datetime:
    moment = parse_timestamp(text)
    if moment is None:
        raise invalid("as_of must be an RFC 3339 timestamp with an offset.")
    return moment


def _detail(dossier: Dossier, state: str, researched_at: str | None, spent_units: int,
            fields: dict) -> JsonResponse:
    return JsonResponse(
        {"dossier_id": dossier.dossier_id, "domain": dossier.domain, "state": state,
         "researched_at": researched_at, "spent_units": spent_units, "fields": fields},
        headers={"Cache-Control": "no-store", "Vary": "Accept"})


async def read(request: Request) -> Response:
    """The dossier screen for a browser, otherwise the dossier as JSON (shared route),
    now or as this service had it at `as_of`."""
    if pages.wants_html(request):
        return pages.shell()
    state, _ = authenticate(request)
    as_of = raw_query_value(request, "as_of")
    moment = None if as_of is None else _moment(as_of)
    dossier = _find(state, request.path_params["domain"])
    if moment is None:
        return _detail(dossier, dossier.state, dossier.researched_at, dossier.spent_units,
                       dossier.fields)
    snapshot = snapshot_at(dossier, moment)
    if snapshot is None:
        raise not_found()
    build, spent_units = snapshot
    return _detail(dossier, "ready", build.time, spent_units, build.fields)


def _date(text: str | None) -> str:
    if text is None or not is_date(text):
        raise invalid("true_at must be a date written YYYY-MM-DD.")
    return text


async def values(request: Request) -> JsonResponse:
    """What the evidence held at `as_of` says was true on `true_at`."""
    state, _ = authenticate(request)
    true_at = _date(raw_query_value(request, "true_at"))
    as_of = raw_query_value(request, "as_of")
    if as_of is None:
        as_of = request.app.state.clock.timestamp()
    moment = _moment(as_of)
    dossier = _find(state, request.path_params["domain"])
    versions = versions_at(dossier, moment)
    if versions is None:
        raise not_found()
    return JsonResponse({"domain": dossier.domain, "true_at": true_at, "as_of": as_of,
                         "fields": values_at(versions, true_at)})


async def history(request: Request) -> JsonResponse:
    state, _ = authenticate(request)
    dossier = _find(state, request.path_params["domain"])
    return JsonResponse({"domain": dossier.domain, "fields": dossier.history})


def _summary(dossier: Dossier) -> dict:
    return {**_handle(dossier), "legal_name": dossier.legal_name,
            "researched_at": dossier.researched_at, "spent_units": dossier.spent_units}


async def listing(request: Request) -> JsonResponse:
    state, _ = authenticate(request)
    params = request.query_params
    limit = query_integer(params.get("limit", "50"), "limit")
    offset = query_integer(params.get("offset", "0"), "offset")
    if not 1 <= limit <= 200:
        raise invalid("limit must be 1 to 200.")
    needle = params.get("q", "").casefold()
    matches = [
        dossier for _, dossier in sorted(state.dossiers.items())
        if needle in dossier.domain.casefold() or needle in (dossier.legal_name or "").casefold()
    ]
    return JsonResponse({"dossiers": [_summary(d) for d in matches[offset:offset + limit]],
                         "has_more": len(matches) > offset + limit})


# `{domain:path}` lets a value containing "/" reach validation and answer 422.
ROUTES = [
    ("POST", "/dossiers", create),
    ("GET", "/dossiers", listing),
    ("POST", "/dossiers/{domain:path}/refresh", refresh),
    ("GET", "/dossiers/{domain:path}/values", values),
    ("GET", "/dossiers/{domain:path}/history", history),
    ("GET", "/dossiers/{domain:path}", read),
]
