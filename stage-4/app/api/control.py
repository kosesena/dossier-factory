"""Health and the unauthenticated control endpoints (spec §3.2-3.4, §10)."""

import asyncio

from starlette.requests import Request
from starlette.responses import Response

from app.clock import parse_timestamp
from app.errors import JsonResponse, invalid
from app.fixtures import load_fixture
from app.requests import (CONTROL_BODY_LIMIT, CONTROL_BODY_SECONDS, read_json_object,
                          string_field)
from app.snapshot import export_document, import_document

# Bounds the memory held by large control bodies being read and parsed at once.
_LARGE_BODIES = asyncio.Semaphore(2)


async def _read_control_body(request: Request) -> dict:
    return await read_json_object(request, CONTROL_BODY_LIMIT, CONTROL_BODY_SECONDS)


async def health(_: Request) -> JsonResponse:
    return JsonResponse({"status": "ok"})


async def reset(request: Request) -> Response:
    async with _LARGE_BODIES:
        state, now = await load_fixture(await _read_control_body(request))
    request.app.state.store.replace(state, clock=now.isoformat())
    request.app.state.clock.set(now)
    return Response(status_code=204)


async def set_clock(request: Request) -> Response:
    body = await read_json_object(request)
    now = parse_timestamp(string_field(body, "now"))
    if now is None:
        raise invalid("now must be an RFC 3339 timestamp with an offset.")
    clock = request.app.state.clock
    if now < clock.now():
        raise invalid("now is earlier than the current time.")
    request.app.state.store.save_clock(now.isoformat())
    clock.set(now)
    return Response(status_code=204)


async def export(request: Request) -> JsonResponse:
    return JsonResponse(export_document(request.app.state.store.state))


async def restore(request: Request) -> Response:
    async with _LARGE_BODIES:
        state = import_document(await _read_control_body(request))
    request.app.state.store.replace(state)
    return Response(status_code=204)


ROUTES = [
    ("GET", "/health", health),
    ("POST", "/_test/reset", reset),
    ("POST", "/_test/clock", set_clock),
    ("GET", "/_test/export", export),
    ("POST", "/_test/import", restore),
]
