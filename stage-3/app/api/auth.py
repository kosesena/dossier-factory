"""Signup and login (spec §6)."""

import re

from starlette.requests import Request

from app.errors import ApiError, JsonResponse, invalid, unauthenticated
from app.passwords import DECOY_HASH, hash_password, verify_password
from app.requests import read_json_object, string_field
from app.state import State, User, new_id
from app.storage import Store

_EMAIL = re.compile(r"[^@\s]+@[^@\s]+")
_EMAIL_LIMIT = 320


def _session(store: Store, user: User, status: int, new_users=()) -> JsonResponse:
    token = store.state.issue_token(user.user_id)
    store.commit(store.state, users=new_users, tokens=[token])
    return JsonResponse(
        {"user_id": user.user_id, "display_name": user.display_name, "token": token},
        status_code=status,
    )


def _ensure_free(state: State, email: str) -> None:
    if state.user_by_email(email) is not None:
        raise ApiError(409, "email_taken", "That email is already registered.")


async def signup(request: Request) -> JsonResponse:
    body = await read_json_object(request)
    email, password, display_name = (
        string_field(body, name) for name in ("email", "password", "display_name"))
    if len(email) > _EMAIL_LIMIT or not _EMAIL.fullmatch(email):
        raise invalid("email must have the form local@domain.")
    if len(password) < 8:
        raise invalid("password must be at least 8 characters.")
    if not 1 <= len(display_name) <= 100:
        raise invalid("display_name must be 1 to 100 characters.")
    store = request.app.state.store
    _ensure_free(store.state, email)
    password_hash = await hash_password(password)
    state = store.state
    _ensure_free(state, email)  # another signup may have won while hashing
    user = User(new_id("u"), email, display_name, password_hash)
    state.add_user(user)
    return _session(store, user, 201, new_users=[user])


async def login(request: Request) -> JsonResponse:
    body = await read_json_object(request)
    email, password = (string_field(body, name) for name in ("email", "password"))
    store = request.app.state.store
    while True:
        state = store.state
        user = state.user_by_email(email)
        matches = await verify_password(password, user.password_hash if user else DECOY_HASH)
        if store.state is state:
            break
    if user is None or not matches:
        raise unauthenticated()
    return _session(store, user, 200)


ROUTES = [("POST", "/auth/signup", signup), ("POST", "/auth/login", login)]
