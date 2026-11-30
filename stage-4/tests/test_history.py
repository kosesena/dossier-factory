"""History, the change feed, the two ways of asking about the past, and durability.

Run from the stage folder with the requirements installed:
    python -m unittest discover -s tests
"""

import copy
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from app.clock import Clock, parse_timestamp
from app.errors import ApiError
from app.history import record_failure, record_ready, snapshot_at, versions_at
from app.passwords import DECOY_HASH
from app.research.versions import values_at
from app.snapshot import export_document, import_document
from app.state import Batch, Dossier, IdempotencyKey, IdempotencyRecord, State, User
from app.storage import Store

DAY = "2026-03-{:02d}T09:00:00+00:00"


def version(url, true_from, origin=None, investor=None, **found):
    """A page version; each keyword is a field or executive title and the name it states.
    Its origin is its host unless given."""
    shared = {"url": url, "excerpt": "", "provider": "nimble", "kind": "own",
              "published_at": None, "true_from": true_from,
              "origin": origin or url.split("/")[2]}
    candidates = []
    for name, value in found.items():
        label = {"title": name} if name in ("cfo", "coo", "cto") else {}
        candidates.append({**shared, "field": "executives" if label else name, **label,
                           "value": value, "excerpt": f"a sentence stating {value}"})
    if investor:
        candidates.append({**shared, "field": "investors", "value": investor,
                           "excerpt": f"a sentence naming {investor}"})
    return {"url": url, "true_from": true_from, "candidates": candidates}


def researched() -> State:
    """Two ready builds around a failed one, the second changing two fields."""
    state = State()
    state.add_user(User("u_1", "a@x.com", "A", DECOY_HASH))
    dossier = state.dossiers["a.test"] = Dossier("d_1", "a.test")
    record_ready(state, dossier, DAY.format(1), 10, [
        version("https://a.test/team", "2025-01-01", ceo="Dana Ruiz", cfo="Ana Silva")])
    record_failure(dossier, DAY.format(2), 3)
    record_ready(state, dossier, DAY.format(3), 20, [
        version("https://a.test/team", "2026-02-01", ceo="Lee Park", cfo="Ana Silva",
                founded_year=2014)])
    return state


class HistoryTest(unittest.TestCase):
    def setUp(self):
        self.state = researched()
        self.dossier = self.state.dossiers["a.test"]

    def test_history_and_feed_follow_field_order(self):
        self.assertEqual([e["type"] for e in self.dossier.history["ceo"]], ["initial", "change"])
        self.assertEqual([e["type"] for e in self.dossier.history["founded_year"]], ["change"])
        self.assertEqual(len(self.dossier.history["executives"]), 1)
        self.assertEqual([(c["seq"], c["field"], c["from"], c["to"]) for c in self.state.changes],
                         [(1, "ceo", "Dana Ruiz", "Lee Park"),
                          (2, "founded_year", None, 2014)])

    def test_learned_at_is_kept_while_a_candidate_or_value_stays(self):
        executives = self.dossier.fields["executives"]
        self.assertEqual(executives["learned_at"], DAY.format(1))
        self.assertEqual(executives["candidates"][0]["learned_at"], DAY.format(1))
        self.assertEqual(executives["candidates"][0]["retrieved_at"], DAY.format(3))
        self.assertEqual(self.dossier.fields["ceo"]["learned_at"], DAY.format(3))

    def test_as_of_takes_the_latest_ready_build_and_all_spending_by_then(self):
        self.assertIsNone(snapshot_at(self.dossier, parse_timestamp("2026-03-01T08:59:59+00:00")))
        build, spent = snapshot_at(self.dossier, parse_timestamp("2026-03-02T11:00:00+02:00"))
        self.assertEqual((build.time, spent), (DAY.format(1), 13))
        record_ready(self.state, self.dossier, "2026-03-03T10:00:00+01:00", 1, [])
        build, spent = snapshot_at(self.dossier, parse_timestamp(DAY.format(3)))
        self.assertEqual((build.time, spent), ("2026-03-03T10:00:00+01:00", 34))

    def test_values_hold_from_each_version_until_the_next(self):
        versions = versions_at(self.dossier, parse_timestamp(DAY.format(3)))
        self.assertEqual(values_at(versions, "2025-06-01")["ceo"]["value"], "Dana Ruiz")
        self.assertEqual(values_at(versions, "2026-02-01")["ceo"]["value"], "Lee Park")
        self.assertIsNone(values_at(versions, "2024-12-31")["ceo"]["value"])


def first_candidate(state):
    return state["dossiers"][0]["builds"][0]["fields"]["ceo"]["candidates"][0]


def first_version_candidate(state):
    """The CEO candidate of the first build's page version."""
    return next(c for c in state["dossiers"][0]["builds"][0]["versions"][0]["candidates"]
                if c["field"] == "ceo")


def executive_candidate(state):
    return next(c for c in state["dossiers"][0]["builds"][0]["versions"][0]["candidates"]
                if c["field"] == "executives")


INVALID = {
    "change missing from the feed": lambda s: s["changes"].pop(),
    "change twice in the feed": lambda s: s["changes"].append({**s["changes"][-1], "seq": 9}),
    "seq not ascending": lambda s: s["changes"][1].update(seq=1),
    "feed value of another type": lambda s: s["changes"][1].update(to=2014.0),
    "feed without its history": lambda s: s["dossiers"][0]["history"]["ceo"].pop(),
    "candidate no version gathered": lambda s: s["dossiers"][0]["builds"][0]["versions"].clear(),
    "failed build with fields": lambda s: s["dossiers"][0]["builds"][1].update(fields={}),
    "bad true_from": lambda s: first_candidate(s).update(true_from="2025-13-01"),
    "no learned_at": lambda s: first_candidate(s).update(learned_at=None),
    "retrieved by another build": lambda s: first_candidate(s).update(retrieved_at=DAY.format(9)),
    "unknown candidate field": lambda s: first_version_candidate(s).update(field="bogus"),
    "unknown executive title": lambda s: executive_candidate(s).update(title="ceo"),
    "title on a company fact": lambda s: first_version_candidate(s).update(title="cfo"),
    "unknown history field": lambda s: s["dossiers"][0]["history"].update(bogus=[]),
    "unknown history type": lambda s: s["dossiers"][0]["history"]["ceo"][1].update(type="bogus"),
    "unknown feed type": lambda s: s["changes"][0].update(type="bogus"),
    "unknown feed field": lambda s: s["changes"][0].update(field="bogus"),
    "unknown build outcome": lambda s: s["dossiers"][0]["builds"][1].update(outcome="bogus"),
    "bad build time": lambda s: s["dossiers"][0]["builds"][1].update(time="soon"),
    "feed from not the value before": lambda s: s["changes"][0].update({"from": "Bogus"}),
    "feed out of field order": lambda s: (
        s["changes"][0].update(seq=2), s["changes"][1].update(seq=1), s["changes"].reverse()),
    "page dated unlike its candidates": lambda s: s["dossiers"][0]["builds"][2]["versions"][0]
        .update(true_from="1900-01-01"),
    "learned after the gathering build": lambda s: first_candidate(s).update(
        learned_at="2099-01-01T00:00:00Z"),
    "later build forgets when it learned": lambda s: s["dossiers"][0]["builds"][2]["fields"]
        ["executives"]["candidates"][0].update(learned_at=DAY.format(3)),
    "field learned at another build": lambda s: s["dossiers"][0]["builds"][2]["fields"]
        ["executives"].update(learned_at=DAY.format(3)),
    "history entry learned at another time": lambda s: s["dossiers"][0]["history"]["ceo"][1]
        .update(learned_at=DAY.format(1)),
    "history value the build did not select": lambda s: s["dossiers"][0]["history"]["ceo"][0]
        .update(value="Someone Else"),
    "selected value the rule does not give": lambda s: s["dossiers"][0]["builds"][0]["fields"]
        ["ceo"].update(value="Someone Else"),
}


class CorroborationTest(unittest.TestCase):
    def build(self, day, *versions):
        record_ready(self.state, self.dossier, DAY.format(day), 1, list(versions))
        return self.dossier.fields

    def setUp(self):
        self.state = State()
        self.dossier = self.state.dossiers["a.test"] = Dossier("d_1", "a.test")

    def test_standing_origins_gather_across_builds_while_the_value_holds(self):
        first = self.build(1, version("https://a.test/", "2025-01-01", ceo="Dana Ruiz"))
        self.assertIsNone(first["ceo"]["corroborated_since"])
        # Only another origin is seen now; the first one still stands.
        second = self.build(2, version("https://b.test/", "2025-01-01", ceo="Dana Ruiz"))
        self.assertEqual((second["ceo"]["corroborated"], second["ceo"]["corroborated_since"]),
                         (False, DAY.format(2)))
        third = self.build(3, version("https://b.test/", "2025-01-01", ceo="Dana Ruiz"))
        self.assertEqual(third["ceo"]["corroborated_since"], DAY.format(2))

    def test_pages_of_one_origin_are_one_source(self):
        fields = self.build(1, version("https://a.test/", None, ceo="Dana Ruiz"),
                            version("https://copy.test/", None, origin="a.test",
                                    ceo="Dana Ruiz"))
        self.assertIsNone(fields["ceo"]["corroborated_since"])

    def test_a_new_value_starts_with_no_standing_origin(self):
        self.build(1, version("https://a.test/", "2025-01-01", ceo="Dana Ruiz"),
                   version("https://b.test/", "2025-01-01", ceo="Dana Ruiz"))
        self.build(2, version("https://a.test/", "2026-01-01", ceo="Lee Park"))
        back = self.build(3, version("https://b.test/", "2027-01-01", ceo="Dana Ruiz"))
        self.assertIsNone(back["ceo"]["corroborated_since"])

    def test_a_member_that_left_does_not_delay_the_others(self):
        ana = (version("https://a.test/", None, cfo="Ana Silva"),
               version("https://b.test/", None, cfo="Ana Silva"))
        self.build(1, *ana)
        joined = self.build(2, *ana, version("https://a.test/t", None, cto="Ben Okafor"))
        self.assertIsNone(joined["executives"]["corroborated_since"])
        left = self.build(3, *ana)
        self.assertEqual(left["executives"]["corroborated_since"], DAY.format(1))

    def test_every_executive_needs_two_origins(self):
        pages = (version("https://a.test/", None, cfo="Ana Silva", cto="Ben Okafor"),
                 version("https://b.test/", None, cfo="Ana Silva"))
        self.assertIsNone(self.build(1, *pages)["executives"]["corroborated_since"])
        later = self.build(2, *pages, version("https://c.test/", None, cto="Ben Okafor"))
        self.assertEqual(later["executives"]["corroborated_since"], DAY.format(2))


def as_stage3(exported):
    """The export a stage-3 service would have made of the same state: no origins,
    corroboration, investors or batches."""
    document_ = copy.deepcopy(exported)
    content = document_["state"]
    content["schema"] = 3
    del content["batches"]
    for record in content["dossiers"]:
        del record["history"]["investors"]
        for build in record["builds"]:
            for page in build["versions"]:
                for candidate in page["candidates"]:
                    del candidate["origin"]
            for result in (build["fields"] or {}).values():
                for added in ("origins", "corroborated", "corroborated_since"):
                    del result[added]
                for candidate in result["candidates"]:
                    del candidate["origin"]
            (build["fields"] or {}).pop("investors", None)
    return document_


def with_a_batch():
    state = researched()
    # The batch ran the dossier's first build, which spent 10.
    state.batches["b_1"] = Batch("b_1", "u_1", 100, ("a.test",), spent_units=10,
                                 researched={"a.test"})
    response = {"batch_id": "b_1", "state": "running", "budget_units": 100, "spent_units": 0,
                "dossiers": [{"domain": "a.test", "state": "building"}]}
    state.idempotency[IdempotencyKey("u_1", "POST", "/batches", "k")] = IdempotencyRecord(
        '{"budget_units": 100, "domains": ["WWW.a.test"]}', response)
    return state


class SnapshotTest(unittest.TestCase):
    def test_batches_and_their_responses_round_trip(self):
        exported = export_document(with_a_batch())
        self.assertEqual(export_document(import_document(copy.deepcopy(exported))), exported)

    def test_batch_spending_must_be_what_its_builds_spent(self):
        exported = export_document(with_a_batch())

        def twice(content):
            content["batches"].append({**content["batches"][0], "batch_id": "b_2"})

        for label, mutate in {
            "one unit more": lambda c: c["batches"][0].update(spent_units=11),
            "one unit less": lambda c: c["batches"][0].update(spent_units=9),
            "build not claimed": lambda c: c["batches"][0].update(researched=[]),
            "build claimed by two batches": twice,
            "build of an unlisted domain": lambda c: c["batches"][0].update(
                researched=["b.test"]),
        }.items():
            with self.subTest(label):
                broken = copy.deepcopy(exported)
                mutate(broken["state"])
                with self.assertRaises(ApiError):
                    import_document(broken)

    def test_stage3_export_keeps_its_builds_history_and_feed(self):
        exported = export_document(researched())
        upgraded = export_document(import_document(as_stage3(exported)))
        self.assertEqual(upgraded, exported)

    def test_stage3_export_that_stage_3_could_not_have_made_is_rejected(self):
        broken = as_stage3(export_document(researched()))
        broken["state"]["dossiers"][0]["builds"][0]["fields"]["ceo"]["value"] = "Someone"
        with self.assertRaises(ApiError):
            import_document(broken)

    def test_backstop_turns_an_unforeseen_error_into_a_rejection(self):
        with mock.patch("app.snapshot.read_document", side_effect=KeyError("bogus")), \
                self.assertLogs("app.snapshot", "ERROR"), \
                self.assertRaises(ApiError) as caught:
            import_document({})
        self.assertEqual((caught.exception.status, caught.exception.code),
                         (422, "validation_failed"))

    def test_own_export_imports_unchanged(self):
        exported = export_document(researched())
        self.assertEqual(export_document(import_document(copy.deepcopy(exported))), exported)

    def test_a_build_timed_before_an_earlier_one_still_round_trips(self):
        # Possible after importing into a service whose clock is behind the export's.
        state = researched()
        record_ready(state, state.dossiers["a.test"], DAY.format(2), 1, [
            version("https://a.test/team", "2026-02-01", ceo="Lee Park")])
        exported = export_document(state)
        self.assertEqual(export_document(import_document(copy.deepcopy(exported))), exported)

    def test_states_outside_the_model_are_rejected(self):
        exported = export_document(researched())
        for label, mutate in INVALID.items():
            with self.subTest(label):
                broken = copy.deepcopy(exported)
                mutate(broken["state"])
                with self.assertRaises(ApiError) as caught:
                    import_document(broken)
                self.assertEqual(caught.exception.status, 422)


class StorageTest(unittest.TestCase):
    def reopened(self, directory):
        clock = Clock()
        return Store(Path(directory), clock), clock

    def test_what_was_committed_is_there_after_reopening(self):
        with tempfile.TemporaryDirectory() as directory:
            store, _ = self.reopened(directory)
            store.replace(researched(), clock=DAY.format(4))
            token = store.state.issue_token("u_1")
            dossier = store.state.dossiers["a.test"]
            changes = record_ready(store.state, dossier, DAY.format(4), 5, [
                version("https://a.test/team", "2025-01-01", ceo="Dana Ruiz")])
            store.commit(store.state, tokens=[token], dossiers=[dossier], changes=changes)
            again, clock = self.reopened(directory)
            self.assertEqual(export_document(again.state), export_document(store.state))
            self.assertEqual(clock.timestamp(), DAY.format(4))

    def test_running_build_is_stored_as_before_it(self):
        with tempfile.TemporaryDirectory() as directory:
            store, _ = self.reopened(directory)
            state = State()
            state.dossiers["new.test"] = Dossier("d_2", "new.test", building=True,
                                                 running_units=25)
            store.replace(state)
            again, _ = self.reopened(directory)
            dossier = again.state.dossiers["new.test"]
            self.assertEqual((dossier.state, dossier.spent_units), ("failed", 0))

    def test_charges_of_a_killed_build_are_kept_once(self):
        with tempfile.TemporaryDirectory() as directory:
            store, _ = self.reopened(directory)
            store.replace(researched())
            dossier = store.state.dossiers["a.test"]
            dossier.building = True
            for units in (25, 10):
                dossier.running_units += units
                store.save_spending(store.state, dossier, DAY.format(5), None)
            for _ in range(2):  # a second restart must not count it again
                again, _ = self.reopened(directory)
                found = again.state.dossiers["a.test"]
                self.assertEqual((found.state, found.researched_at, found.spent_units),
                                 ("failed", DAY.format(3), 68))
            before = snapshot_at(found, parse_timestamp(DAY.format(4)))[1]
            after = snapshot_at(found, parse_timestamp(DAY.format(5)))[1]
            self.assertEqual((before, after), (33, 68))
            exported = export_document(again.state)
            self.assertEqual(export_document(import_document(exported)), exported)

    def test_finished_or_replaced_builds_leave_no_charge_behind(self):
        with tempfile.TemporaryDirectory() as directory:
            store, _ = self.reopened(directory)
            store.replace(researched())
            dossier = store.state.dossiers["a.test"]
            dossier.running_units = 9
            store.save_spending(store.state, dossier, DAY.format(5), None)
            dossier.running_units = 0
            record_failure(dossier, DAY.format(5), 9)
            store.commit(store.state, dossiers=[dossier], ended=[dossier])
            self.assertEqual(self.reopened(directory)[0].state.dossiers["a.test"].spent_units, 42)
            dossier.running_units = 4
            store.save_spending(store.state, dossier, DAY.format(6), None)
            store.replace(researched())
            self.assertEqual(self.reopened(directory)[0].state.dossiers["a.test"].spent_units, 33)

    def test_replace_removes_the_previous_state(self):
        with tempfile.TemporaryDirectory() as directory:
            store, _ = self.reopened(directory)
            store.replace(researched())
            store.replace(State())
            again, _ = self.reopened(directory)
            self.assertEqual(export_document(again.state), export_document(State()))


if __name__ == "__main__":
    unittest.main()
