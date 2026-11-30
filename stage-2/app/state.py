"""In-memory service state.

All reads and writes happen on the event loop without awaiting in between, so
each handler's read-modify-write is atomic. Reset and import swap in a whole new
State; work that started against an old one can detect that and cannot affect
the new one.
"""

import secrets
from dataclasses import dataclass, field

FIELD_NAMES = ("legal_name", "hq_city", "ceo", "founded_year", "headcount_range", "funding_total")
HEADCOUNT_RANGES = ("1-10", "11-50", "51-200", "201-500", "501-1000", "1001-5000", "5001-10000",
                    "10001+")
ID_LIMIT = 64
IDEMPOTENCY_KEY_LIMIT = 255


def new_id(prefix: str) -> str:
    return f"{prefix}_{secrets.token_hex(12)}"


def unknown_fields() -> dict:
    return {name: {"value": None, "status": "unknown", "citations": [], "candidates": []}
            for name in FIELD_NAMES}


@dataclass(frozen=True)
class User:
    user_id: str
    email: str
    display_name: str
    password_hash: str


@dataclass
class Dossier:
    dossier_id: str
    domain: str
    # Outcome of the last finished build: "ready", "failed", or None before one finishes.
    outcome: str | None = None
    researched_at: str | None = None
    spent_units: int = 0
    fields: dict = field(default_factory=unknown_fields)
    building: bool = False
    # spent_units as it stood when the running build started; used by export.
    spent_before_build: int = 0

    @property
    def state(self) -> str:
        return "building" if self.building else self.outcome or "failed"

    @property
    def legal_name(self) -> str | None:
        return self.fields["legal_name"]["value"]


@dataclass(frozen=True)
class IdempotencyKey:
    user_id: str
    method: str
    path: str
    key: str


@dataclass(frozen=True)
class IdempotencyRecord:
    fingerprint: str
    response: dict


class State:
    def __init__(self):
        self.users: dict[str, User] = {}
        self.user_ids_by_email: dict[str, str] = {}
        self.tokens: dict[str, str] = {}
        self.dossiers: dict[str, Dossier] = {}
        self.idempotency: dict[IdempotencyKey, IdempotencyRecord] = {}

    def add_user(self, user: User) -> None:
        self.users[user.user_id] = user
        self.user_ids_by_email[user.email] = user.user_id

    def user_by_email(self, email: str) -> User | None:
        user_id = self.user_ids_by_email.get(email)
        return None if user_id is None else self.users[user_id]

    def issue_token(self, user_id: str) -> str:
        token = secrets.token_urlsafe(32)
        self.tokens[token] = user_id
        return token


class Store:
    """Holds the current State."""

    def __init__(self):
        self.state = State()
