"""Runs dossier builds in the background, at most one per dossier."""

import asyncio
import logging

from app.history import record_failure, record_ready
from app.research import run_build
from app.state import Batch, Dossier, State
from app.storage import Store

log = logging.getLogger(__name__)


class BuildRunner:
    def __init__(self, store: Store):
        self._store = store
        self._tasks: set[asyncio.Task] = set()

    def start(self, state: State, dossier: Dossier, build_time: str,
              batch: Batch | None = None,
              **limits: int) -> list[tuple[str, str, str | None]]:
        """Start a build unless one is already running for this dossier. Returns the
        `(domain, time, batch id)` of a build started, for the caller to commit as running.
        `limits` may give the engine a `budget` below its own."""
        if dossier.building:
            return []
        dossier.building = True
        if batch is not None:
            batch.running[dossier.domain] = dossier
        task = asyncio.create_task(self._run(state, dossier, build_time, batch, limits))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return [(dossier.domain, build_time, None if batch is None else batch.batch_id)]

    async def _run(self, state: State, dossier: Dossier, build_time: str,
                   batch: Batch | None, limits: dict[str, int]) -> None:
        def replaced() -> bool:
            return self._store.state is not state

        def may_spend(units: int) -> bool:
            """Whether a call costing `units` may be sent. The engine reserves it with
            `on_spend` at once, without awaiting, so the budget cannot be taken twice."""
            return not replaced() and (batch is None or batch.admits(units))

        def on_spend(units: int) -> None:
            """Reserve units before a call, or release them (negative) when refused."""
            dossier.running_units += units
            if batch is not None:
                batch.spent_units += units
            if not replaced():
                self._store.save_spending(state, dossier, build_time, batch)

        versions = None
        try:
            # The task may first run after a reset already replaced the state.
            if not replaced():
                outcome = await run_build(dossier.domain, on_spend=on_spend, cancelled=replaced,
                                          may_spend=may_spend, **limits)
                if outcome.ok:
                    versions = outcome.versions
        except Exception:
            log.exception("build failed unexpectedly for %s", dossier.domain)
        # A build cancelled by reset or import leaves nothing behind.
        if not replaced():
            self._finish(state, dossier, build_time, batch, versions)

    def _finish(self, state: State, dossier: Dossier, build_time: str, batch: Batch | None,
                versions: list | None) -> None:
        spent, dossier.running_units = dossier.running_units, 0
        dossier.building = False
        if batch is not None:
            batch.end_build(dossier.domain)
        changes = []
        if versions is None:
            record_failure(dossier, build_time, spent)
        else:
            try:
                changes = record_ready(state, dossier, build_time, spent, versions)
            except Exception:
                log.exception("build result could not be recorded for %s", dossier.domain)
                record_failure(dossier, build_time, spent)
        self._store.commit(state, dossiers=[dossier], changes=changes, ended=[dossier],
                           batches=[] if batch is None else [batch])
