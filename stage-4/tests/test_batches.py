"""A batch's shared budget, and what a stop in the middle of its builds leaves.

Run from the stage folder with the requirements installed:
    python -m unittest discover -s tests
"""

import asyncio
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from app.builds import BuildRunner
from app.clock import Clock
from app.history import record_failure
from app.passwords import DECOY_HASH
from app.snapshot import export_document, import_document
from app.state import Batch, Dossier, State, User
from app.storage import Store

NOW = "2026-03-01T09:00:00+00:00"
DOMAINS = ("a.test", "b.test", "c.test")


class BatchTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.store = Store(self.directory, Clock())
        state = State()
        state.add_user(User("u_1", "a@x.com", "A", DECOY_HASH))
        self.store.replace(state)
        self.release = asyncio.Event()
        self.sent = []

    async def engine(self, domain, *, on_spend, cancelled, may_spend, budget=80):
        """Reserves four calls of 3 units, has the second refused by the provider, and
        waits before ending."""
        for number in range(4):
            if may_spend(3):
                on_spend(3)
                self.sent.append(domain)
                if number == 1:
                    on_spend(-3)
        await self.release.wait()
        return SimpleNamespace(ok=True, versions=[])

    def start(self, budget):
        state, runner = self.store.state, BuildRunner(self.store)
        batch = state.batches["b_1"] = Batch("b_1", "u_1", budget, DOMAINS)
        started = []
        for domain in DOMAINS:
            dossier = state.dossiers[domain] = Dossier(f"d_{domain}", domain)
            started += runner.start(state, dossier, NOW, batch)
        self.store.commit(state, batches=[batch], dossiers=list(state.dossiers.values()),
                          started=started)
        return batch, runner

    async def settle(self):
        for _ in range(5):
            await asyncio.sleep(0)

    async def test_the_builds_share_the_budget_and_never_exceed_it(self):
        with mock.patch("app.builds.run_build", self.engine):
            batch, _ = self.start(budget=14)
            await self.settle()
            spent = sum(d.spent_units for d in self.store.state.dossiers.values())
            self.assertEqual((batch.state, batch.spent_units, spent), ("running", 12, 12))
            self.release.set()
            await self.settle()
        self.assertEqual((batch.state, batch.spent_units), ("done", 12))
        import_document(export_document(self.store.state))
        self.assertEqual({d.state for d in self.store.state.dossiers.values()}, {"ready"})

    def test_shares_add_up_to_the_budget(self):
        batch = Batch("b_3", "u_1", 200, DOMAINS)
        self.assertEqual([batch.share(number, 3) for number in range(3)], [67, 67, 66])

    async def test_the_first_call_that_does_not_fit_closes_the_batch(self):
        batch = Batch("b_2", "u_1", 20, ("a.test",))
        self.assertTrue(batch.admits(15))
        batch.spent_units = 15
        self.assertFalse(batch.admits(6))
        self.assertFalse(batch.admits(1))  # it would fit, but the batch is closed
        batch.spent_units = 0              # a release does not reopen it
        self.assertFalse(batch.admits(1))

    async def test_a_stop_keeps_reservations_and_ends_the_builds_as_failed(self):
        with mock.patch("app.builds.run_build", self.engine):
            self.start(budget=100)
            await self.settle()
            exported = export_document(self.store.state)
            again = Store(self.directory, Clock()).state
        batch = again.batches["b_1"]
        self.assertEqual((batch.state, batch.spent_units), ("done", 27))
        self.assertEqual([(d.state, d.spent_units) for d in again.dossiers.values()],
                         [("failed", 9)] * 3)
        self.assertEqual(batch.researched, set(DOMAINS))
        # What was settled at the start is itself a valid state, also after a restart.
        self.assertEqual(export_document(Store(self.directory, Clock()).state),
                         export_document(again))
        # An export taken mid-batch holds none of what the running builds spent.
        restored = import_document(exported)
        self.assertEqual((restored.batches["b_1"].spent_units,
                          restored.dossiers["a.test"].spent_units), (0, 0))
        # A later build of such a dossier is not the batch's, so it still exports validly.
        record_failure(restored.dossiers["a.test"], NOW, 12)
        import_document(export_document(restored))

    async def test_a_build_with_no_call_yet_also_ends_after_a_stop(self):
        with mock.patch("app.builds.run_build", self.engine):
            self.start(budget=100)
            again = Store(self.directory, Clock()).state
        self.assertEqual({(d.state, d.spent_units) for d in again.dossiers.values()},
                         {("failed", 0)})


if __name__ == "__main__":
    unittest.main()
