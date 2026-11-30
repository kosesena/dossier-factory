"""Export and import of the whole service state (spec §10).

Import checks every part of the document and builds a complete new State before
the caller swaps it in, so a rejected document changes nothing.
"""

from dataclasses import asdict

from app.clock import parse_timestamp
from app.domains import normalise_domain
from app.errors import invalid
from app.passwords import is_password_hash
from app.requests import is_text
from app.state import FIELD_NAMES, Dossier, IdempotencyKey, IdempotencyRecord, State, User

TRACK = "dossier"
FORMAT_VERSION = 1


def _export_dossier(dossier: Dossier) -> dict:
    """A dossier mid-build is written as it stood before that build."""
    return {
        "dossier_id": dossier.dossier_id,
        "domain": dossier.domain,
        "outcome": dossier.outcome or "failed",
        "researched_at": dossier.researched_at,
        "spent_units": dossier.spent_before_build if dossier.building else dossier.spent_units,
        "fields": dossier.fields,
    }


def export_document(state: State) -> dict:
    return {
        "track": TRACK,
        "format_version": FORMAT_VERSION,
        "state": {
            "users": [asdict(user) for user in state.users.values()],
            "tokens": dict(state.tokens),
            "dossiers": [_export_dossier(d) for d in state.dossiers.values()],
            "idempotency": [{**asdict(claim), **asdict(record)}
                            for claim, record in state.idempotency.items()],
        },
    }


def _require(condition: bool) -> None:
    if not condition:
        raise invalid("The state to import is not valid.")


def _object(value: object, keys: tuple[str, ...]) -> dict:
    _require(isinstance(value, dict) and set(value) == set(keys))
    return value


def _array(value: object) -> list:
    _require(isinstance(value, list))
    return value


def _text(value: object) -> str:
    _require(is_text(value))
    return value


def _count(value: object) -> int:
    _require(type(value) is int and value >= 0)
    return value


def _field(name: str, value: object) -> dict:
    result = _object(value, ("value", "status", "citations"))
    citations = _array(result["citations"])
    if result["value"] is None:
        _require(result["status"] == "unknown" and not citations)
    else:
        _require(result["status"] == "known" and bool(citations))
        if name in ("founded_year", "funding_total"):
            _count(result["value"])
        else:
            _text(result["value"])
    for citation in citations:
        _object(citation, ("url", "excerpt", "provider"))
        _text(citation["url"])
        _text(citation["excerpt"])
        _require(citation["provider"] in ("nimble", "tavily"))
    return result


def _dossier(value: object) -> Dossier:
    item = _object(value, ("dossier_id", "domain", "outcome", "researched_at", "spent_units",
                           "fields"))
    domain = _text(item["domain"])
    _require(normalise_domain(domain) == domain)
    _require(item["outcome"] in ("ready", "failed"))
    researched_at = item["researched_at"]
    if researched_at is None:
        _require(item["outcome"] == "failed")
    else:
        _require(parse_timestamp(_text(researched_at)) is not None)
    fields = _object(item["fields"], FIELD_NAMES)
    return Dossier(
        dossier_id=_text(item["dossier_id"]),
        domain=domain,
        outcome=item["outcome"],
        researched_at=researched_at,
        spent_units=_count(item["spent_units"]),
        fields={name: _field(name, fields[name]) for name in FIELD_NAMES},
    )


def _add_users(state: State, items: list) -> None:
    for value in items:
        item = _object(value, ("user_id", "email", "display_name", "password_hash"))
        user = User(_text(item["user_id"]), _text(item["email"]), _text(item["display_name"]),
                    item["password_hash"])
        _require(is_password_hash(user.password_hash))
        _require(user.user_id not in state.users and user.email not in state.user_ids_by_email)
        state.add_user(user)


def _add_idempotency(state: State, items: list) -> None:
    for value in items:
        item = _object(value, ("user_id", "method", "path", "key", "fingerprint", "response"))
        claim = IdempotencyKey(*(_text(item[n]) for n in ("user_id", "method", "path", "key")))
        _require(claim.user_id in state.users and claim not in state.idempotency)
        response = _object(item["response"], ("dossier_id", "domain", "state"))
        for part in response.values():
            _text(part)
        state.idempotency[claim] = IdempotencyRecord(_text(item["fingerprint"]), response)


def import_document(document: dict) -> State:
    _require(document.get("track") == TRACK)
    _require(type(document.get("format_version")) is int
             and document["format_version"] == FORMAT_VERSION)
    content = _object(document.get("state"), ("users", "tokens", "dossiers", "idempotency"))
    state = State()
    _add_users(state, _array(content["users"]))
    _require(isinstance(content["tokens"], dict))
    for token, user_id in content["tokens"].items():
        _require(_text(user_id) in state.users)
        state.tokens[_text(token)] = user_id
    for value in _array(content["dossiers"]):
        dossier = _dossier(value)
        _require(dossier.domain not in state.dossiers)
        state.dossiers[dossier.domain] = dossier
    _add_idempotency(state, _array(content["idempotency"]))
    return state
