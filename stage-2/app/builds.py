"""Runs dossier builds in the background, at most one per dossier."""

import asyncio
import logging

from app.research import run_build
from app.state import Dossier, State, Store

log = logging.getLogger(__name__)


def _retrieved(fields: dict, build_time: str) -> dict:
    """The engine's fields with each candidate stamped with the build's time."""
    return {
        name: {**result, "candidates": [{**candidate, "retrieved_at": build_time}
                                        for candidate in result["candidates"]]}
        for name, result in fields.items()
    }


class BuildRunner:
    def __init__(self, store: Store):
        self._store = store
        self._tasks: set[asyncio.Task] = set()

    def start(self, state: State, dossier: Dossier, build_time: str) -> None:
        """Start a build unless one is already running for this dossier."""
        if dossier.building:
            return
        dossier.building = True
        dossier.spent_before_build = dossier.spent_units
        task = asyncio.create_task(self._run(state, dossier, build_time))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _run(self, state: State, dossier: Dossier, build_time: str) -> None:
        def replaced() -> bool:
            return self._store.state is not state

        def on_spend(units: int) -> None:
            dossier.spent_units += units

        fields = None
        try:
            # The task may first run after a reset already replaced the state.
            if not replaced():
                outcome = await run_build(dossier.domain, on_spend=on_spend, cancelled=replaced)
                if outcome.ok:
                    fields = _retrieved(outcome.fields, build_time)
        except Exception:
            log.exception("build failed unexpectedly for %s", dossier.domain)
        finally:
            # A replaced state is unreachable, so these writes cannot leak into the new one.
            if fields is None:
                dossier.outcome = "failed"
            else:
                dossier.outcome = "ready"
                dossier.fields = fields
                dossier.researched_at = build_time
            dossier.building = False
