"""Dossier endpoints (spec §8)."""

from starlette.requests import Request
from starlette.responses import Response

from app.api import pages
from app.api.idempotency import idempotency_key, run_once
from app.api.session import authenticate
from app.domains import normalise_domain
from app.errors import JsonResponse, invalid, not_found
from app.requests import query_integer, read_json_object, string_field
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

    def operation() -> tuple[int, dict]:
        domain = normalise_domain(string_field(body, "domain"))
        dossier = state.dossiers.get(domain)
        if dossier is not None:
            return 200, _handle(dossier)
        dossier = state.dossiers[domain] = Dossier(new_id("d"), domain)
        request.app.state.builds.start(state, dossier, request.app.state.clock.timestamp())
        return 202, _handle(dossier)

    meaningful = {"domain": body["domain"]} if "domain" in body else {}
    return run_once(request, state, user, key, meaningful, operation)


async def refresh(request: Request) -> JsonResponse:
    state, user = authenticate(request)
    key = idempotency_key(request)

    def operation() -> tuple[int, dict]:
        dossier = _find(state, request.path_params["domain"])
        request.app.state.builds.start(state, dossier, request.app.state.clock.timestamp())
        return 202, _handle(dossier)

    return run_once(request, state, user, key, {}, operation)


async def read(request: Request) -> Response:
    """The dossier screen for a browser, otherwise the dossier as JSON (shared route)."""
    if pages.wants_html(request):
        return pages.shell()
    state, _ = authenticate(request)
    dossier = _find(state, request.path_params["domain"])
    return JsonResponse({**_handle(dossier), "researched_at": dossier.researched_at,
                         "spent_units": dossier.spent_units, "fields": dossier.fields},
                        headers={"Cache-Control": "no-store", "Vary": "Accept"})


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
    ("GET", "/dossiers/{domain:path}", read),
]
