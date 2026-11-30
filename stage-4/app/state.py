"""In-memory service state.

All reads and writes happen on the event loop without awaiting in between, so
each handler's read-modify-write is atomic. Reset and import swap in a whole new
State; work that started against an old one can detect that and cannot affect
the new one. `storage.Store` makes it durable.
"""

import secrets
from dataclasses import dataclass, field

FIELD_NAMES = ("legal_name", "hq_city", "ceo", "founded_year", "headcount_range", "funding_total")
HEADCOUNT_RANGES = ("1-10", "11-50", "51-200", "201-500", "501-1000", "1001-5000", "5001-10000",
                    "10001+")
EXECUTIVES = "executives"
EXECUTIVE_TITLES = ("cfo", "coo", "cto")
INVESTORS = "investors"
# Every field of a dossier, in the order the change feed numbers them.
ALL_FIELDS = (*FIELD_NAMES, EXECUTIVES, INVESTORS)
BATCH_DOMAIN_LIMIT = 50
# No build spends more (stage-1 spec §9).
BUILD_BUDGET_LIMIT = 80
BATCH_BUDGET_LIMIT = 100_000
ID_LIMIT = 64
IDEMPOTENCY_KEY_LIMIT = 255


def new_id(prefix: str) -> str:
    return f"{prefix}_{secrets.token_hex(12)}"


def unknown_fields() -> dict:
    return {name: {"value": None, "status": "unknown", "citations": [], "true_from": None,
                   "learned_at": None, "candidates": [], "origins": [], "corroborated": False,
                   "corroborated_since": None}
            for name in ALL_FIELDS}


def empty_history() -> dict:
    return {name: [] for name in ALL_FIELDS}


@dataclass(frozen=True)
class User:
    user_id: str
    email: str
    display_name: str
    password_hash: str


@dataclass(frozen=True)
class Build:
    """A finished build. A ready one keeps the fields as they stood when it completed
    and the page versions it gathered; neither is changed afterwards."""

    time: str
    outcome: str  # "ready" or "failed"
    spent_units: int
    fields: dict | None = None
    versions: list = field(default_factory=list)


@dataclass
class Dossier:
    dossier_id: str
    domain: str
    # Outcome of the last finished build: "ready", "failed", or None before one finishes.
    outcome: str | None = None
    builds: list[Build] = field(default_factory=list)
    history: dict = field(default_factory=empty_history)
    # Spending an earlier stage's export reports for no build that is known.
    untimed_units: int = 0
    building: bool = False
    running_units: int = 0

    @property
    def state(self) -> str:
        return "building" if self.building else self.outcome or "failed"

    @property
    def last_ready(self) -> Build | None:
        return next((b for b in reversed(self.builds) if b.outcome == "ready"), None)

    @property
    def fields(self) -> dict:
        build = self.last_ready
        return unknown_fields() if build is None else build.fields

    @property
    def researched_at(self) -> str | None:
        build = self.last_ready
        return None if build is None else build.time

    @property
    def spent_units(self) -> int:
        return (self.untimed_units + sum(b.spent_units for b in self.builds)
                + self.running_units)

    @property
    def legal_name(self) -> str | None:
        return self.fields["legal_name"]["value"]


@dataclass
class Batch:
    """Several first builds under one budget (stage-4 spec, Batches)."""

    batch_id: str
    user_id: str
    budget_units: int
    domains: tuple[str, ...]
    # Reserved or billed by its builds; never more than the budget.
    spent_units: int = 0
    # The domains whose first build was this batch's and has been recorded: their
    # spending is what a finished batch's spending consists of.
    researched: set[str] = field(default_factory=set)
    # Set by the first call that did not fit the budget. Not kept on disk or in
    # exports: it matters only while builds run, and none survives either.
    closed: bool = False
    # The dossiers whose build by this batch is still running, by domain.
    running: dict[str, Dossier] = field(default_factory=dict)

    @property
    def state(self) -> str:
        return "running" if self.running else "done"

    def share(self, number: int, builds: int) -> int:
        """The part of the budget the engine plans build `number` of `builds` around, so
        that the first calls of some do not take what the others need to read pages."""
        return self.budget_units // builds + (number < self.budget_units % builds)

    def admits(self, units: int) -> bool:
        """Whether the batch may make a call costing `units`. The first that would
        take it past its budget closes it to every later call (D4-7)."""
        if self.spent_units + units > self.budget_units:
            self.closed = True
        return not self.closed

    def end_build(self, domain: str) -> None:
        """Count the batch's build of `domain` among those that have been recorded."""
        self.running.pop(domain, None)
        self.researched.add(domain)

    @property
    def settled_units(self) -> int:
        """What its recorded builds spent."""
        return self.spent_units - sum(d.running_units for d in self.running.values())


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
        self.batches: dict[str, Batch] = {}
        # The change feed, in ascending seq.
        self.changes: list[dict] = []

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
