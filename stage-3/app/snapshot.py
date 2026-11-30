"""Export and import of the whole service state (spec §10; stage-3 spec, Upgrades).

Import checks every part of the document against the model (types, value ranges
and the references between parts) and builds a complete new State before the
caller swaps it in, so a rejected document changes nothing. Everything a running
service can export must pass these checks. `storage.py` keeps the same records
on disk.
"""

import json
from collections import Counter
from dataclasses import asdict

from app.checks import an_array, an_object, count, filled, require, text, timestamp
from app.domains import is_host_name, normalise_domain
from app.imported_fields import (as_json, check_date, check_source, check_value,
                                 field_of_build, version)
from app.passwords import is_password_hash
from app.state import (ALL_FIELDS, ID_LIMIT, IDEMPOTENCY_KEY_LIMIT, Build, Dossier,
                       IdempotencyKey, IdempotencyRecord, State, User)
from app.upgrade import upgraded_dossier

TRACK = "dossier"
FORMAT_VERSION = 1
# The shape of `state`. Stage 1 exported none and stage 2 exported 2.
SCHEMA = 3
_STAGE2_SCHEMA = 2
_PARTS = ("users", "tokens", "dossiers", "idempotency")
_CHANGE_KEYS = ("seq", "domain", "field", "type", "from", "to", "true_from", "learned_at")


def user_record(user: User) -> dict:
    return asdict(user)


def dossier_record(dossier: Dossier) -> dict:
    """A dossier mid-build is written as it stood before that build."""
    return {
        "dossier_id": dossier.dossier_id,
        "domain": dossier.domain,
        "outcome": dossier.outcome or "failed",
        "untimed_units": dossier.untimed_units,
        "builds": [dict(vars(build)) for build in dossier.builds],
        "history": dossier.history,
    }


def idempotency_row(claim: IdempotencyKey, record: IdempotencyRecord) -> dict:
    return {**asdict(claim), **asdict(record)}


def change_record(change: dict) -> dict:
    return change


def export_parts(state: State) -> dict:
    return {
        "users": [user_record(user) for user in state.users.values()],
        "tokens": dict(state.tokens),
        "dossiers": [dossier_record(d) for d in state.dossiers.values()],
        "idempotency": [idempotency_row(claim, record)
                        for claim, record in state.idempotency.items()],
        "changes": list(state.changes),
    }


def state_document(**parts) -> dict:
    return {"track": TRACK, "format_version": FORMAT_VERSION,
            "state": {"schema": SCHEMA, **parts}}


def export_document(state: State) -> dict:
    return state_document(**export_parts(state))


def _domain(value: object) -> str:
    domain = text(value)
    require(is_host_name(domain))
    return domain


def _version_candidates(versions: list) -> Counter:
    return Counter(as_json(candidate) for item in versions for candidate in item["candidates"])


def _field_candidates(fields: dict) -> Counter:
    return Counter(
        as_json({"field": name, **{k: v for k, v in candidate.items()
                                   if k not in ("retrieved_at", "learned_at", "selected")}})
        for name, result in fields.items() for candidate in result["candidates"])


def _build(value: object) -> Build:
    item = an_object(value, ("time", "outcome", "spent_units", "fields", "versions"))
    time, spent_units = timestamp(item["time"]), count(item["spent_units"])
    versions = [version(entry) for entry in an_array(item["versions"])]
    if item["outcome"] == "failed":
        require(item["fields"] is None and not versions)
        return Build(time, "failed", spent_units)
    require(item["outcome"] == "ready")
    stored = an_object(item["fields"], ALL_FIELDS)
    fields = {name: field_of_build(name, stored[name], time) for name in ALL_FIELDS}
    require(len({entry["url"] for entry in versions}) == len(versions))
    # A build's fields hold exactly the candidates of the pages it gathered.
    require(_field_candidates(fields) == _version_candidates(versions))
    return Build(time, "ready", spent_units, fields, versions)


def _history_entry(name: str, value: object) -> None:
    entry = an_object(value, ("type", "value", "true_from", "learned_at", "citations"))
    require(entry["type"] in ("initial", "change", "correction"))
    citations = an_array(entry["citations"])
    if entry["value"] is None:
        require(entry["true_from"] is None and not citations)
    else:
        check_value(name, entry["value"])
        require(bool(citations))
    check_date(entry["true_from"])
    timestamp(entry["learned_at"])
    for citation in citations:
        check_source(an_object(citation, ("url", "excerpt", "provider")))


def _current_dossier(value: object) -> Dossier:
    item = an_object(value, ("dossier_id", "domain", "outcome", "untimed_units", "builds",
                             "history"))
    require(item["outcome"] in ("ready", "failed"))
    history = an_object(item["history"], ALL_FIELDS)
    for name in ALL_FIELDS:
        for entry in an_array(history[name]):
            _history_entry(name, entry)
    dossier = Dossier(
        dossier_id=filled(item["dossier_id"], ID_LIMIT), domain=item["domain"],
        outcome=item["outcome"], builds=[_build(b) for b in an_array(item["builds"])],
        history=history, untimed_units=count(item["untimed_units"]))
    if dossier.last_ready is None:
        require(dossier.outcome == "failed" and not any(history.values()))
    return dossier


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


def _add_dossiers(state: State, items: list, schema: int | None) -> None:
    ids = set()
    for value in items:
        if schema == SCHEMA:
            dossier = _current_dossier(value)
        else:
            dossier = upgraded_dossier(value, from_stage1=schema is None)
        _domain(dossier.domain)
        require(dossier.domain not in state.dossiers and dossier.dossier_id not in ids)
        ids.add(dossier.dossier_id)
        state.dossiers[dossier.domain] = dossier


def _feed_identity(domain: str, name: str, kind: str, learned_at: str, value: object,
                   true_from: str | None) -> str:
    return as_json([domain, name, kind, learned_at, value, true_from])


def _add_changes(state: State, items: list) -> None:
    """The feed must hold each change and correction of the histories exactly once."""
    last = 0
    for value in items:
        item = an_object(value, _CHANGE_KEYS)
        require(count(item["seq"]) > last)
        last = item["seq"]
        require(item["domain"] in state.dossiers and item["field"] in ALL_FIELDS)
        require(item["type"] in ("change", "correction"))
        for side in ("from", "to"):
            if item[side] is not None:
                check_value(item["field"], item[side])
        check_date(item["true_from"])
        timestamp(item["learned_at"])
        state.changes.append(item)
    recorded = Counter(
        _feed_identity(domain, name, e["type"], e["learned_at"], e["value"], e["true_from"])
        for domain, dossier in state.dossiers.items()
        for name, entries in dossier.history.items()
        for e in entries if e["type"] != "initial")
    require(recorded == Counter(
        _feed_identity(c["domain"], c["field"], c["type"], c["learned_at"], c["to"],
                       c["true_from"]) for c in state.changes))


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
    """Accepts an export of this stage, of stage 2 or of stage 1."""
    require(document.get("track") == TRACK)
    require(type(document.get("format_version")) is int
            and document["format_version"] == FORMAT_VERSION)
    content = document.get("state")
    require(isinstance(content, dict))
    schema = content.get("schema")
    if "schema" not in content:
        content = an_object(content, _PARTS)
    else:
        require(type(schema) is int and schema in (_STAGE2_SCHEMA, SCHEMA))
        extra = ("schema", "changes") if schema == SCHEMA else ("schema",)
        content = an_object(content, (*_PARTS, *extra))
    state = State()
    _add_users(state, an_array(content["users"]))
    _add_tokens(state, content["tokens"])
    _add_dossiers(state, an_array(content["dossiers"]), schema)
    _add_idempotency(state, an_array(content["idempotency"]))
    _add_changes(state, an_array(content.get("changes", [])))
    return state
