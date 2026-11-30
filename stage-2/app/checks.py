"""Assertions about an imported document; any failure rejects the whole import."""

from app.clock import parse_timestamp
from app.errors import invalid
from app.requests import is_text


def require(condition: bool) -> None:
    if not condition:
        raise invalid("The state to import is not valid.")


def an_object(value: object, keys: tuple[str, ...]) -> dict:
    require(isinstance(value, dict) and set(value) == set(keys))
    return value


def an_array(value: object) -> list:
    require(isinstance(value, list))
    return value


def text(value: object) -> str:
    require(is_text(value))
    return value


def filled(value: object, limit: int | None = None) -> str:
    """A non-empty string of at most `limit` characters."""
    result = text(value)
    require(bool(result) and (limit is None or len(result) <= limit))
    return result


def count(value: object) -> int:
    require(type(value) is int and value >= 0)
    return value


def timestamp(value: object) -> str:
    require(parse_timestamp(text(value)) is not None)
    return value
