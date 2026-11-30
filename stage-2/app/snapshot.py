"""Export and import of the whole service state (spec §10).

Import checks every part of the document against the model (types, value ranges
and the references between parts) and builds a complete new State before the
caller swaps it in, so a rejected document changes nothing. Everything a running
service can export must pass these checks.
"""

import json
from dataclasses import asdict

from app.checks import an_array, an_object, count, filled, require, text, timestamp
from app.domains import is_host_name, normalise_domain
from app.imported_fields import stage1_field, stage2_field
from app.passwords import is_password_hash
from app.state import (FIELD_NAMES, ID_LIMIT, IDEMPOTENCY_KEY_LIMIT, Dossier, IdempotencyKey,
                       IdempotencyRecord, State, User, unknown_fields)

TRACK = "dossier"
FORMAT_VERSION = 1
# The shape of `state`; stage 1 exported none, its fields having no candidates.
SCHEMA = 2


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
            "schema": SCHEMA,
            "users": [asdict(user) for user in state.users.values()],
            "tokens": dict(state.tokens),
            "dossiers": [_export_dossier(d) for d in state.dossiers.values()],
            "idempotency": [{**asdict(claim), **asdict(record)}
                            for claim, record in state.idempotency.items()],
        },
    }


def _domain(value: object) -> str:
    domain = text(value)
    require(is_host_name(domain))
    return domain


def _dossier(value: object, from_stage1: bool) -> Dossier:
    item = an_object(value, ("dossier_id", "domain", "outcome", "researched_at", "spent_units",
                             "fields"))
    require(item["outcome"] in ("ready", "failed"))
    researched_at = item["researched_at"]
    if researched_at is not None:
        timestamp(researched_at)
    stored = an_object(item["fields"], FIELD_NAMES)
    if from_stage1:
        fields = {name: stage1_field(name, stored[name], researched_at) for name in FIELD_NAMES}
    else:
        fields = {name: stage2_field(name, stored[name], researched_at) for name in FIELD_NAMES}
    if researched_at is None:
        # No build ever completed ready.
        require(item["outcome"] == "failed" and fields == unknown_fields())
    return Dossier(
        dossier_id=filled(item["dossier_id"], ID_LIMIT),
        domain=_domain(item["domain"]),
        outcome=item["outcome"],
        researched_at=researched_at,
        spent_units=count(item["spent_units"]),
        fields=fields,
    )


def _add_users(state: State, items: list) -> None:
    for value in items:
        item = an_object(value, ("user_id", "email", "display_name", "password_hash"))
        user = User(filled(item["user_id"], ID_LIMIT), text(item["email"]),
                    text(item["display_name"]), item["password_hash"])
        require(is_password_hash(user.password_hash))
        require(user.user_id not in state.users and user.email not in state.user_ids_by_email)
        state.add_user(user)


def _add_tokens(state: State, tokens: object) -> None:
    require(isinstance(tokens, dict))
    for token, user_id in tokens.items():
        require(text(user_id) in state.users)
        state.tokens[filled(token)] = user_id


def _add_dossiers(state: State, items: list, from_stage1: bool) -> None:
    ids = set()
    for value in items:
        dossier = _dossier(value, from_stage1)
        require(dossier.domain not in state.dossiers and dossier.dossier_id not in ids)
        ids.add(dossier.dossier_id)
        state.dossiers[dossier.domain] = dossier


def _check_request(claim: IdempotencyKey, fingerprint: str, domain: str) -> None:
    """The claimed request must be one of the two idempotent writes, for `domain`."""
    try:
        body = json.loads(fingerprint)
    except (ValueError, RecursionError):
        require(False)
    require(claim.method == "POST")
    if claim.path == "/dossiers":
        require(isinstance(body, dict) and set(body) == {"domain"})
        named = text(body["domain"])
    else:
        require(body == {} and claim.path.startswith("/dossiers/")
                 and claim.path.endswith("/refresh"))
        named = claim.path.removeprefix("/dossiers/").removesuffix("/refresh")
    require(normalise_domain(named) == domain)


def _add_idempotency(state: State, items: list) -> None:
    for value in items:
        item = an_object(value, ("user_id", "method", "path", "key", "fingerprint", "response"))
        claim = IdempotencyKey(text(item["user_id"]), text(item["method"]),
                               text(item["path"]), filled(item["key"], IDEMPOTENCY_KEY_LIMIT))
        require(claim.user_id in state.users and claim not in state.idempotency)
        response = an_object(item["response"], ("dossier_id", "domain", "state"))
        dossier = state.dossiers.get(_domain(response["domain"]))
        require(dossier is not None and response["dossier_id"] == dossier.dossier_id)
        require(response["state"] in ("building", "ready", "failed"))
        fingerprint = text(item["fingerprint"])
        _check_request(claim, fingerprint, dossier.domain)
        state.idempotency[claim] = IdempotencyRecord(fingerprint, response)


def import_document(document: dict) -> State:
    """Accepts an export of this stage or of stage 1, which records no `schema`."""
    require(document.get("track") == TRACK)
    require(type(document.get("format_version")) is int
            and document["format_version"] == FORMAT_VERSION)
    content = document.get("state")
    from_stage1 = not (isinstance(content, dict) and "schema" in content)
    parts = ("users", "tokens", "dossiers", "idempotency")
    content = an_object(content, parts if from_stage1 else (*parts, "schema"))
    require(from_stage1 or (type(content["schema"]) is int and content["schema"] == SCHEMA))
    state = State()
    _add_users(state, an_array(content["users"]))
    _add_tokens(state, content["tokens"])
    _add_dossiers(state, an_array(content["dossiers"]), from_stage1)
    _add_idempotency(state, an_array(content["idempotency"]))
    return state
