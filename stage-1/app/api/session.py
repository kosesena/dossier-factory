"""Bearer-token authentication."""

from starlette.requests import Request

from app.errors import unauthenticated
from app.state import State, User


def authenticate(request: Request) -> tuple[State, User]:
    """Resolve the caller against the current state.

    Call it again after any await: reset or import may have replaced the state.
    """
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    state: State = request.app.state.store.state
    user_id = state.tokens.get(token.strip()) if scheme.lower() == "bearer" else None
    if user_id is None:
        raise unauthenticated()
    return state, state.users[user_id]
