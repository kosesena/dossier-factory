"""Reading untrusted input: bounded bodies, strict JSON, typed fields, query integers."""

import asyncio
import json
import re
from urllib.parse import unquote

from starlette.requests import Request

from app.errors import ApiError, invalid, malformed

API_BODY_LIMIT = 1024 * 1024
CONTROL_BODY_LIMIT = 64 * 1024 * 1024
API_BODY_SECONDS = 4.0
CONTROL_BODY_SECONDS = 8.0

_DIGITS = re.compile(r"[0-9]+")
_HUGE = 10**18


def _too_large() -> ApiError:
    return ApiError(413, "payload_too_large", "The request body is too large.")


async def _read(request: Request, limit: int) -> bytes:
    declared = request.headers.get("content-length", "")
    if _DIGITS.fullmatch(declared) and query_integer(declared, "content-length") > limit:
        raise _too_large()
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > limit:
            raise _too_large()
    return bytes(body)


def _integer(digits: str) -> int:
    """An absurdly long integer is still an integer, out of every range, not a parse error."""
    return int(digits) if len(digits) <= 4000 else _HUGE * (-1 if digits[0] == "-" else 1)


def _reject_constant(name: str):
    raise ValueError(f"{name} is not JSON")


async def read_json_object(request: Request, limit: int = API_BODY_LIMIT,
                           seconds: float = API_BODY_SECONDS) -> dict:
    try:
        raw = await asyncio.wait_for(_read(request, limit), seconds)
    except TimeoutError:
        raise malformed("The request body did not arrive in time.") from None
    try:
        value = json.loads(raw.decode("utf-8"), parse_constant=_reject_constant,
                           parse_int=_integer)
    except (ValueError, RecursionError):
        raise malformed("The request body is not valid JSON.") from None
    if not isinstance(value, dict):
        raise malformed("The request body must be a JSON object.")
    return value


def is_text(value: object) -> bool:
    """True for a string that can be encoded again (no lone surrogates)."""
    if not isinstance(value, str):
        return False
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def string_field(body: dict, name: str) -> str:
    if name not in body:
        raise invalid(f"{name} is required.")
    value = body[name]
    if not isinstance(value, str):
        raise malformed(f"{name} must be a string.")
    if not is_text(value):
        raise invalid(f"{name} is not valid text.")
    return value


def raw_query_value(request: Request, name: str) -> str | None:
    """A query value with `+` kept as written: a timestamp's offset has one, and a
    client need not escape it."""
    for pair in request.url.query.split("&"):
        key, _, value = pair.partition("=")
        if unquote(key) == name:
            return unquote(value)
    return None


def query_integer(text: str, name: str) -> int:
    """A plain-decimal-digits integer; absurdly long ones saturate instead of failing."""
    if not _DIGITS.fullmatch(text):
        raise invalid(f"{name} must be written in decimal digits.")
    significant = text.lstrip("0") or "0"
    return _HUGE if len(significant) > 18 else int(significant)
