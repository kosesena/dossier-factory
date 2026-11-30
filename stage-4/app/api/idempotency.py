"""Idempotent writes (spec §7).

A key is claimed per user, method and path, and only by a 2xx outcome. The
lookup, the operation and the record are made without awaiting, so concurrent
identical requests take effect exactly once. The record is written to disk with
what the operation changed before the response is sent.
"""

import json
from collections.abc import Callable

from starlette.requests import Request

from app.errors import ApiError, JsonResponse, invalid
from app.state import IDEMPOTENCY_KEY_LIMIT, IdempotencyKey, IdempotencyRecord, State, User


def idempotency_key(request: Request) -> str:
    raw = next((value for name, value in request.headers.raw if name == b"idempotency-key"), b"")
    try:
        key = raw.decode("utf-8")
    except UnicodeDecodeError:
        key = raw.decode("latin-1")
    if not key:
        raise ApiError(400, "missing_idempotency_key", "The Idempotency-Key header is required.")
    if len(key) > IDEMPOTENCY_KEY_LIMIT:
        raise invalid(f"Idempotency-Key must be 1 to {IDEMPOTENCY_KEY_LIMIT} characters.")
    return key


def run_once(request: Request, state: State, user: User, key: str, meaningful_body: dict,
             operation: Callable[[], tuple[int, dict, dict]]) -> JsonResponse:
    """Replay a claimed key, or run `operation` (raises on 4xx) and record it.

    The operation returns the status, the response and what it changed, as the
    arguments of `Store.commit`.
    """
    claim = IdempotencyKey(user.user_id, request.method, request.url.path, key)
    fingerprint = json.dumps(meaningful_body, sort_keys=True)
    record = state.idempotency.get(claim)
    if record is not None:
        if record.fingerprint != fingerprint:
            raise ApiError(409, "idempotency_key_reuse",
                           "This key was already used with a different body.")
        return JsonResponse(record.response, status_code=200)
    status, response, changed = operation()
    state.idempotency[claim] = IdempotencyRecord(fingerprint, response)
    request.app.state.store.commit(state, claims=[claim], **changed)
    return JsonResponse(response, status_code=status)
