"""Export and import of the whole service state (spec §10).

Import checks every part of the document against the model (types, value ranges
and the references between parts) and builds a complete new State before the
caller swaps it in, so a rejected document changes nothing. Everything a running
service can export must pass these checks.
"""

import json
from dataclasses import asdict

from app.clock import parse_timestamp
from app.domains import is_host_name, normalise_domain
from app.errors import invalid
from app.passwords import is_password_hash
from app.requests import is_text
from app.state import (FIELD_NAMES, HEADCOUNT_RANGES, ID_LIMIT, IDEMPOTENCY_KEY_LIMIT, Dossier,
                       IdempotencyKey, IdempotencyRecord, State, User, unknown_fields)

TRACK = "dossier"
FORMAT_VERSION = 1
_EXCERPT_LIMIT = 500
_PROVIDERS = ("nimble", "tavily")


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


def _filled(value: object, limit: int | None = None) -> str:
    """A non-empty string of at most `limit` characters."""
    text = _text(value)
    _require(bool(text) and (limit is None or len(text) <= limit))
    return text


def _count(value: object) -> int:
    _require(type(value) is int and value >= 0)
    return value


def _domain(value: object) -> str:
    domain = _text(value)
    _require(is_host_name(domain))
    return domain


def _field_value(name: str, value: object) -> None:
    """The value domains of spec §4 and the year range of Appendix A.4."""
    if name == "founded_year":
        _require(1800 <= _count(value) <= 2099)
    elif name == "funding_total":
        _count(value)
    elif name == "headcount_range":
        _require(value in HEADCOUNT_RANGES)
    else:
        _require(_filled(value) == value.strip())


def _citation(value: object) -> None:
    item = _object(value, ("url", "excerpt", "provider"))
    _filled(item["url"])
    _filled(item["excerpt"], _EXCERPT_LIMIT)
    _require(item["provider"] in _PROVIDERS)


def _field(name: str, value: object) -> dict:
    result = _object(value, ("value", "status", "citations"))
    citations = _array(result["citations"])
    if result["value"] is None:
        _require(result["status"] == "unknown" and not citations)
    else:
        _require(result["status"] == "known" and bool(citations))
        _field_value(name, result["value"])
    for citation in citations:
        _citation(citation)
    return result


def _dossier(value: object) -> Dossier:
    item = _object(value, ("dossier_id", "domain", "outcome", "researched_at", "spent_units",
                           "fields"))
    _require(item["outcome"] in ("ready", "failed"))
    fields = _object(item["fields"], FIELD_NAMES)
    fields = {name: _field(name, fields[name]) for name in FIELD_NAMES}
    researched_at = item["researched_at"]
    if researched_at is None:
        # No build ever completed ready.
        _require(item["outcome"] == "failed" and fields == unknown_fields())
    else:
        _require(parse_timestamp(_text(researched_at)) is not None)
    return Dossier(
        dossier_id=_filled(item["dossier_id"], ID_LIMIT),
        domain=_domain(item["domain"]),
        outcome=item["outcome"],
        researched_at=researched_at,
        spent_units=_count(item["spent_units"]),
        fields=fields,
    )


def _add_users(state: State, items: list) -> None:
    for value in items:
        item = _object(value, ("user_id", "email", "display_name", "password_hash"))
        user = User(_filled(item["user_id"], ID_LIMIT), _text(item["email"]),
                    _text(item["display_name"]), item["password_hash"])
        _require(is_password_hash(user.password_hash))
        _require(user.user_id not in state.users and user.email not in state.user_ids_by_email)
        state.add_user(user)


def _add_tokens(state: State, tokens: object) -> None:
    _require(isinstance(tokens, dict))
    for token, user_id in tokens.items():
        _require(_text(user_id) in state.users)
        state.tokens[_filled(token)] = user_id


def _add_dossiers(state: State, items: list) -> None:
    ids = set()
    for value in items:
        dossier = _dossier(value)
        _require(dossier.domain not in state.dossiers and dossier.dossier_id not in ids)
        ids.add(dossier.dossier_id)
        state.dossiers[dossier.domain] = dossier


def _check_request(claim: IdempotencyKey, fingerprint: str, domain: str) -> None:
    """The claimed request must be one of the two idempotent writes, for `domain`."""
    try:
        body = json.loads(fingerprint)
    except (ValueError, RecursionError):
        _require(False)
    _require(claim.method == "POST")
    if claim.path == "/dossiers":
        _require(isinstance(body, dict) and set(body) == {"domain"})
        named = _text(body["domain"])
    else:
        _require(body == {} and claim.path.startswith("/dossiers/")
                 and claim.path.endswith("/refresh"))
        named = claim.path.removeprefix("/dossiers/").removesuffix("/refresh")
    _require(normalise_domain(named) == domain)


def _add_idempotency(state: State, items: list) -> None:
    for value in items:
        item = _object(value, ("user_id", "method", "path", "key", "fingerprint", "response"))
        claim = IdempotencyKey(_text(item["user_id"]), _text(item["method"]),
                               _text(item["path"]), _filled(item["key"], IDEMPOTENCY_KEY_LIMIT))
        _require(claim.user_id in state.users and claim not in state.idempotency)
        response = _object(item["response"], ("dossier_id", "domain", "state"))
        dossier = state.dossiers.get(_domain(response["domain"]))
        _require(dossier is not None and response["dossier_id"] == dossier.dossier_id)
        _require(response["state"] in ("building", "ready", "failed"))
        fingerprint = _text(item["fingerprint"])
        _check_request(claim, fingerprint, dossier.domain)
        state.idempotency[claim] = IdempotencyRecord(fingerprint, response)


def import_document(document: dict) -> State:
    _require(document.get("track") == TRACK)
    _require(type(document.get("format_version")) is int
             and document["format_version"] == FORMAT_VERSION)
    content = _object(document.get("state"), ("users", "tokens", "dossiers", "idempotency"))
    state = State()
    _add_users(state, _array(content["users"]))
    _add_tokens(state, content["tokens"])
    _add_dossiers(state, _array(content["dossiers"]))
    _add_idempotency(state, _array(content["idempotency"]))
    return state
