"""Batches (stage-4 spec)."""

from starlette.requests import Request

from app.api.idempotency import idempotency_key, run_once
from app.api.session import authenticate
from app.domains import normalise_domain
from app.errors import JsonResponse, invalid, malformed, not_found
from app.requests import read_json_object
from app.state import (BATCH_BUDGET_LIMIT, BATCH_DOMAIN_LIMIT, BUILD_BUDGET_LIMIT, Batch,
                       Dossier, State, new_id)


def _view(state: State, batch: Batch) -> dict:
    return {"batch_id": batch.batch_id, "state": batch.state,
            "budget_units": batch.budget_units, "spent_units": batch.spent_units,
            "dossiers": [{"domain": domain, "state": state.dossiers[domain].state}
                         for domain in batch.domains]}


def _budget(body: dict) -> int:
    """Any JSON type but an integer in range is 422, ahead of the 400 for a wrong type."""
    budget = body.get("budget_units")
    if type(budget) is not int or not 1 <= budget <= BATCH_BUDGET_LIMIT:
        raise invalid(f"budget_units must be an integer from 1 to {BATCH_BUDGET_LIMIT}.")
    return budget


def _domains(body: dict) -> tuple[str, ...]:
    if "domains" not in body:
        raise invalid("domains is required.")
    entries = body["domains"]
    if not isinstance(entries, list) or not all(isinstance(e, str) for e in entries):
        raise malformed("domains must be an array of strings.")
    if not 1 <= len(entries) <= BATCH_DOMAIN_LIMIT:
        raise invalid(f"domains must hold 1 to {BATCH_DOMAIN_LIMIT} entries.")
    domains = tuple(normalise_domain(entry) for entry in entries)
    if len(set(domains)) != len(domains):
        raise invalid("domains names one company twice.")
    return domains


async def create(request: Request) -> JsonResponse:
    authenticate(request)
    key = idempotency_key(request)
    body = await read_json_object(request)
    state, user = authenticate(request)

    def operation() -> tuple[int, dict, dict]:
        budget, domains = _budget(body), _domains(body)
        batch = Batch(new_id("b"), user.user_id, budget, domains)
        state.batches[batch.batch_id] = batch
        build_time = request.app.state.clock.timestamp()
        # An existing dossier is not researched and costs the batch nothing.
        dossiers = [Dossier(new_id("d"), d) for d in domains if d not in state.dossiers]
        started = []
        for number, dossier in enumerate(dossiers):
            state.dossiers[dossier.domain] = dossier
            started += request.app.state.builds.start(
                state, dossier, build_time, batch,
                budget=min(BUILD_BUDGET_LIMIT, batch.share(number, len(dossiers))))
        return 202, _view(state, batch), {
            "batches": [batch], "dossiers": dossiers, "started": started}

    meaningful = {name: body[name] for name in ("domains", "budget_units") if name in body}
    return run_once(request, state, user, key, meaningful, operation)


async def read(request: Request) -> JsonResponse:
    state, user = authenticate(request)
    batch = state.batches.get(request.path_params["batch_id"])
    if batch is None or batch.user_id != user.user_id:
        raise not_found()
    return JsonResponse(_view(state, batch))


ROUTES = [("POST", "/batches", create), ("GET", "/batches/{batch_id}", read)]
