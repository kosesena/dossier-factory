"""The change feed (stage-3 spec, `GET /changes`)."""

from bisect import bisect_right

from starlette.requests import Request

from app.api.session import authenticate
from app.errors import JsonResponse, invalid
from app.requests import query_integer


async def feed(request: Request) -> JsonResponse:
    state, _ = authenticate(request)
    since = query_integer(request.query_params.get("since", "0"), "since")
    limit = query_integer(request.query_params.get("limit", "50"), "limit")
    if not 1 <= limit <= 200:
        raise invalid("limit must be 1 to 200.")
    start = bisect_right(state.changes, since, key=lambda change: change["seq"])
    return JsonResponse({"changes": state.changes[start:start + limit],
                         "has_more": len(state.changes) > start + limit})


ROUTES = [("GET", "/changes", feed)]
