"""Turns a reset fixture (spec §4) into a fresh State."""

import asyncio
from datetime import datetime

from app.clock import parse_timestamp
from app.errors import invalid, malformed
from app.passwords import hash_password
from app.requests import string_field
from app.state import ID_LIMIT, State, User

USER_LIMIT = 1000


def _user_entry(entry: object) -> dict[str, str]:
    if not isinstance(entry, dict):
        raise malformed("Each user must be an object.")
    return {name: string_field(entry, name)
            for name in ("id", "email", "password", "display_name")}


async def load_fixture(fixture: dict) -> tuple[State, datetime]:
    """Validate everything first, so a rejected fixture changes nothing."""
    now = parse_timestamp(string_field(fixture, "now"))
    if now is None:
        raise invalid("now must be an RFC 3339 timestamp with an offset.")
    entries = fixture.get("users", [])
    if not isinstance(entries, list):
        raise malformed("users must be an array.")
    if len(entries) > USER_LIMIT:
        raise invalid(f"A fixture holds at most {USER_LIMIT} users.")
    users = [_user_entry(entry) for entry in entries]
    for unique in ("id", "email"):
        if len({user[unique] for user in users}) != len(users):
            raise invalid(f"Two users share an {unique}.")
    if any(not 1 <= len(user["id"]) <= ID_LIMIT for user in users):
        raise invalid(f"A user id must be 1 to {ID_LIMIT} characters.")
    hashes = await asyncio.gather(*(hash_password(user["password"]) for user in users))
    state = State()
    for user, password_hash in zip(users, hashes):
        state.add_user(User(user["id"], user["email"], user["display_name"], password_hash))
    return state, now
