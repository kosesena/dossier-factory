"""Export and import of the whole service state (spec §10; stage-3 spec, Upgrades).

Import checks every part of the document against the model (types, value ranges
and the references between parts) and builds a complete new State before the
caller swaps it in, so a rejected document changes nothing. Everything a running
service can export must pass these checks. `storage.py` keeps the same records
on disk.
"""

import json
import logging
from dataclasses import asdict

from app.checks import an_array, an_object, count, filled, require, text, timestamp
from app.domains import is_host_name, normalise_domain
from app.errors import invalid
from app.history import build_effects, feed_entry
from app.imported_fields import as_json, check_pages, version
from app.passwords import is_password_hash
from app.state import (ALL_FIELDS, BATCH_BUDGET_LIMIT, BATCH_DOMAIN_LIMIT,
                       BUILD_BUDGET_LIMIT, ID_LIMIT, IDEMPOTENCY_KEY_LIMIT, Batch, Build,
                       Dossier, IdempotencyKey, IdempotencyRecord, State, User)
from app.upgrade import upgraded_dossier, upgraded_stage3_dossier

log = logging.getLogger(__name__)

TRACK = "dossier"
FORMAT_VERSION = 1
# The shape of `state`. Stage 1 exported none; stages 2 and 3 exported 2 and 3.
SCHEMA = 4
_STAGE2_SCHEMA = 2
_STAGE3_SCHEMA = 3
_PARTS = ("users", "tokens", "dossiers", "idempotency")
# The parts a schema holds beyond those.
_MORE_PARTS = {_STAGE2_SCHEMA: ("schema",), _STAGE3_SCHEMA: ("schema", "changes"),
               SCHEMA: ("schema", "changes", "batches")}
_BATCH_KEYS = ("batch_id", "user_id", "budget_units", "spent_units", "domains",
               "researched")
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


def batch_record(batch: Batch) -> dict:
    """As its dossiers are written: without the builds still running."""
    return {"batch_id": batch.batch_id, "user_id": batch.user_id,
            "budget_units": batch.budget_units, "spent_units": batch.settled_units,
            "domains": list(batch.domains),
            "researched": [d for d in batch.domains if d in batch.researched]}


def export_parts(state: State) -> dict:
    return {
        "users": [user_record(user) for user in state.users.values()],
        "tokens": dict(state.tokens),
        "dossiers": [dossier_record(d) for d in state.dossiers.values()],
        "idempotency": [idempotency_row(claim, record)
                        for claim, record in state.idempotency.items()],
        "changes": list(state.changes),
        "batches": [batch_record(b) for b in state.batches.values()],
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


def _build(value: object) -> Build:
    """A build record's own parts; `_replay` checks its fields."""
    item = an_object(value, ("time", "outcome", "spent_units", "fields", "versions"))
    time, spent_units = timestamp(item["time"]), count(item["spent_units"])
    versions = [version(entry) for entry in an_array(item["versions"])]
    if item["outcome"] == "failed":
        require(item["fields"] is None and not versions)
        return Build(time, "failed", spent_units)
    require(item["outcome"] == "ready")
    return Build(time, "ready", spent_units, an_object(item["fields"], ALL_FIELDS), versions)


def _replay(dossier: Dossier) -> list[dict]:
    """Make the dossier again from its builds' times and page versions. Every stored
    field (with its selection and `learned_at`s) and the history must be exactly what
    that gives. Returns the feed entries it gives, in order."""
    again = Dossier(dossier.dossier_id, dossier.domain)
    feed = []
    for build in dossier.builds:
        if build.outcome == "ready":
            check_pages(build.versions)
            fields, entries = build_effects(again, build.versions, build.time)
            require(as_json(fields) == as_json(build.fields))
            for name, entry, before in entries:
                again.history[name].append(entry)
                change = feed_entry(dossier.domain, name, entry, before)
                if change is not None:
                    feed.append(change)
        again.builds.append(build)
    require(as_json(again.history) == as_json(dossier.history))
    return feed


def _current_dossier(value: object) -> Dossier:
    item = an_object(value, ("dossier_id", "domain", "outcome", "untimed_units", "builds",
                             "history"))
    require(item["outcome"] in ("ready", "failed"))
    dossier = Dossier(
        dossier_id=filled(item["dossier_id"], ID_LIMIT), domain=item["domain"],
        outcome=item["outcome"], builds=[_build(b) for b in an_array(item["builds"])],
        history=an_object(item["history"], ALL_FIELDS),
        untimed_units=count(item["untimed_units"]))
    if dossier.last_ready is None:
        require(dossier.outcome == "failed")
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


def _add_dossiers(state: State, items: list, schema: int | None) -> dict[str, list]:
    """Add the dossiers and return the feed entries each one's builds give."""
    ids, feeds = set(), {}
    for value in items:
        if schema == SCHEMA:
            dossier = _current_dossier(value)
        elif schema == _STAGE3_SCHEMA:
            dossier = upgraded_stage3_dossier(value)
        else:
            dossier = upgraded_dossier(value, from_stage1=schema is None)
        _domain(dossier.domain)
        require(dossier.domain not in state.dossiers and dossier.dossier_id not in ids)
        ids.add(dossier.dossier_id)
        state.dossiers[dossier.domain] = dossier
        # Upgraded dossiers too: whatever is accepted must be exportable again.
        feeds[dossier.domain] = _replay(dossier)
    return feeds


def _add_changes(state: State, items: list, feeds: dict[str, list]) -> None:
    """The feed holds each dossier's changes exactly once, numbered in the order its
    builds made them."""
    last = 0
    found = {domain: [] for domain in feeds}
    for value in items:
        item = an_object(value, _CHANGE_KEYS)
        require(count(item["seq"]) > last)
        last = item["seq"]
        require(text(item["domain"]) in found)
        found[item["domain"]].append({k: v for k, v in item.items() if k != "seq"})
        state.changes.append(item)
    require(as_json(found) == as_json(feeds))


def _batch_builds(state: State, researched: tuple, taken: set) -> int:
    """What the builds a batch says it ran spent: each its dossier's first build, of no
    other batch, and within a build's budget."""
    require(len(set(researched)) == len(researched) and not taken.intersection(researched))
    taken.update(researched)
    builds = [state.dossiers[domain].builds[:1] for domain in researched]
    require(all(first and first[0].spent_units <= BUILD_BUDGET_LIMIT for first in builds))
    return sum(first[0].spent_units for first in builds)


def _add_batches(state: State, items: list) -> None:
    taken: set[str] = set()
    for value in items:
        item = an_object(value, _BATCH_KEYS)
        batch_id = filled(item["batch_id"], ID_LIMIT)
        require(batch_id not in state.batches and text(item["user_id"]) in state.users)
        budget = count(item["budget_units"])
        require(1 <= budget <= BATCH_BUDGET_LIMIT and count(item["spent_units"]) <= budget)
        domains = tuple(_domain(entry) for entry in an_array(item["domains"]))
        require(1 <= len(domains) <= BATCH_DOMAIN_LIMIT and len(set(domains)) == len(domains))
        require(all(domain in state.dossiers for domain in domains))
        researched = tuple(_domain(entry) for entry in an_array(item["researched"]))
        require(set(researched) <= set(domains))
        require(item["spent_units"] == _batch_builds(state, researched, taken))
        state.batches[batch_id] = Batch(batch_id, item["user_id"], budget, domains,
                                        spent_units=item["spent_units"],
                                        researched=set(researched))


def _claimed_body(claim: IdempotencyKey, fingerprint: str) -> object:
    try:
        body = json.loads(fingerprint)
    except (ValueError, RecursionError):
        require(False)
    require(claim.method == "POST")
    return body


def _check_batch_claim(state: State, claim: IdempotencyKey, fingerprint: str,
                       value: object) -> dict:
    """A completed `POST /batches`: its request and its original response."""
    body = an_object(_claimed_body(claim, fingerprint), ("domains", "budget_units"))
    response = an_object(value, ("batch_id", "state", "budget_units", "spent_units",
                                 "dossiers"))
    batch = state.batches.get(text(response["batch_id"]))
    require(batch is not None and batch.user_id == claim.user_id)
    require(count(body["budget_units"]) == batch.budget_units
            == count(response["budget_units"]))
    named = tuple(normalise_domain(text(entry)) for entry in an_array(body["domains"]))
    require(named == batch.domains)
    require(response["state"] in ("running", "done")
            and count(response["spent_units"]) <= batch.budget_units)
    listed = [an_object(entry, ("domain", "state")) for entry in
              an_array(response["dossiers"])]
    require(tuple(entry["domain"] for entry in listed) == batch.domains)
    require(all(entry["state"] in ("building", "ready", "failed") for entry in listed))
    return response


def _check_request(claim: IdempotencyKey, fingerprint: str, domain: str) -> None:
    """The claimed request must be one of the two dossier writes, for `domain`."""
    body = _claimed_body(claim, fingerprint)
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
        fingerprint = text(item["fingerprint"])
        if claim.path == "/batches":
            response = _check_batch_claim(state, claim, fingerprint, item["response"])
        else:
            response = an_object(item["response"], ("dossier_id", "domain", "state"))
            dossier = state.dossiers.get(_domain(response["domain"]))
            require(dossier is not None and response["dossier_id"] == dossier.dossier_id)
            require(response["state"] in ("building", "ready", "failed"))
            _check_request(claim, fingerprint, dossier.domain)
        state.idempotency[claim] = IdempotencyRecord(fingerprint, response)


def import_document(document: dict) -> State:
    """The State an export of this stage or of any earlier one describes."""
    try:
        return read_document(document)
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError):
        # A backstop: the checks should reject first, so what lands here is a gap in them.
        log.exception("import validation failed unexpectedly")
        raise invalid("The state to import is not valid.") from None


def read_document(document: dict) -> State:
    """`import_document` without its backstop, so that tests can see a missing check."""
    require(document.get("track") == TRACK)
    require(type(document.get("format_version")) is int
            and document["format_version"] == FORMAT_VERSION)
    content = document.get("state")
    require(isinstance(content, dict))
    schema = content.get("schema")
    if "schema" not in content:
        content = an_object(content, _PARTS)
    else:
        require(type(schema) is int and schema in _MORE_PARTS)
        content = an_object(content, (*_PARTS, *_MORE_PARTS[schema]))
    state = State()
    _add_users(state, an_array(content["users"]))
    _add_tokens(state, content["tokens"])
    feeds = _add_dossiers(state, an_array(content["dossiers"]), schema)
    _add_batches(state, an_array(content.get("batches", [])))
    _add_idempotency(state, an_array(content["idempotency"]))
    _add_changes(state, an_array(content.get("changes", [])), feeds)
    return state
