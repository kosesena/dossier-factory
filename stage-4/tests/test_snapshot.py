"""Import upgrades stage-1 and stage-2 exports and rejects states outside the model.
(`test_history.py` covers this stage's own exports.)

Run from the stage folder with the requirements installed:
    python -m unittest discover -s tests
"""

import copy
import unittest

from app.errors import ApiError
from app.passwords import DECOY_HASH
from app.research.selection import select
from app.snapshot import export_document, import_document

RESEARCHED = "2026-03-01T09:00:00+00:00"
CITATION = {"url": "https://a.test/about", "excerpt": "e", "provider": "nimble"}
VALUES = {"legal_name": "A, Inc.", "hq_city": "Lisbon", "ceo": "Dana Ruiz",
          "founded_year": 2014, "headcount_range": "51-200", "funding_total": 0}


def candidate(value) -> dict:
    return {**CITATION, "value": value, "kind": "own", "published_at": None,
            "retrieved_at": RESEARCHED, "selected": True}


def stage2_selection(candidates) -> dict:
    """A field as stage 2 stored it: the selection without what stage 3 added."""
    result = select([{**c, "origin": "a.test"} for c in candidates])
    for added_later in ("true_from", "origins", "corroborated"):
        del result[added_later]
    for entry in result["candidates"]:
        del entry["origin"]
    return result


def document(domain="a.test") -> dict:
    """A stage-2 export: one researched dossier and both kinds of idempotency record."""
    response = {"dossier_id": "d_1", "domain": domain, "state": "building"}
    return {"track": "dossier", "format_version": 1, "state": {
        "schema": 2,
        "users": [{"user_id": "u_1", "email": "a@x.com", "display_name": "A",
                   "password_hash": DECOY_HASH}],
        "tokens": {"token": "u_1"},
        "dossiers": [{"dossier_id": "d_1", "domain": domain, "outcome": "ready",
                      "researched_at": RESEARCHED, "spent_units": 7,
                      "fields": {name: stage2_selection([candidate(value)])
                                 for name, value in VALUES.items()}}],
        "idempotency": [
            {"user_id": "u_1", "method": "POST", "path": "/dossiers", "key": "k",
             "fingerprint": f'{{"domain": "WWW.{domain}"}}', "response": response},
            {"user_id": "u_1", "method": "POST", "path": f"/dossiers/www.{domain}/refresh",
             "key": "k", "fingerprint": "{}", "response": response},
        ],
    }}


def stage1_document() -> dict:
    """The same state as stage 1 exported it: no schema and no candidates."""
    exported = document()
    del exported["state"]["schema"]
    pages = [dict(CITATION), {**CITATION, "excerpt": "another sentence of that page"},
             {**CITATION, "url": "https://b.test/profile"}]
    exported["state"]["dossiers"][0]["fields"] = {
        name: {"value": value, "status": "known", "citations": pages}
        for name, value in VALUES.items()}
    return exported


def dossier(state):
    return state["dossiers"][0]


def field(state, name):
    return dossier(state)["fields"][name]


def recandidate(state, name, **changes):
    """Change a field's only candidate, keeping the field consistent with it."""
    changed = field(state, name)
    entry = changed["candidates"][0]
    entry.update(changes)
    changed["value"] = entry["value"]
    changed["citations"] = [{key: entry[key] for key in ("url", "excerpt", "provider")}]


def add_candidate(state, name, **changes):
    """Add a copy of a field's candidate, keeping the field as the rule would make it."""
    candidates = field(state, name)["candidates"]
    dossier(state)["fields"][name] = stage2_selection(
        [*candidates, {**candidates[0], **changes}])


def publish(state, published_at):
    """Date the one page every field of the document cites."""
    for name in VALUES:
        recandidate(state, name, published_at=published_at)


def record(state):
    return state["idempotency"][0]


INVALID = {
    "headcount outside enum": lambda s: recandidate(s, "headcount_range", value="invalid-range"),
    "year below 1800": lambda s: recandidate(s, "founded_year", value=1700),
    "year above 2099": lambda s: recandidate(s, "founded_year", value=2100),
    "negative funding": lambda s: recandidate(s, "funding_total", value=-1),
    "boolean funding": lambda s: recandidate(s, "funding_total", value=True),
    "empty string value": lambda s: recandidate(s, "ceo", value=""),
    "padded string value": lambda s: recandidate(s, "hq_city", value=" Lisbon"),
    "empty excerpt": lambda s: recandidate(s, "legal_name", excerpt=""),
    "long excerpt": lambda s: recandidate(s, "legal_name", excerpt="e" * 501),
    "empty url": lambda s: recandidate(s, "legal_name", url=""),
    "unknown provider": lambda s: recandidate(s, "ceo", provider="other"),
    "unknown kind": lambda s: recandidate(s, "ceo", kind="blog"),
    "bad publication time": lambda s: recandidate(s, "ceo", published_at="yesterday"),
    "publication time the rule cannot read": lambda s: recandidate(
        s, "ceo", published_at="2026-01-01T00:00:00z"),
    "field value of another JSON type": lambda s: field(s, "founded_year").update(value=2014.0),
    "two selected candidates": lambda s: (
        add_candidate(s, "ceo", value="Sam Ortiz"),
        field(s, "ceo")["candidates"][1].update(selected=True)),
    "no kind from a browser vendor": lambda s: recandidate(s, "ceo", kind=None, provider="kernel"),
    "one page published at two times": lambda s: recandidate(
        s, "ceo", published_at="2026-01-01T00:00:00+00:00"),
    "one page twice for a value": lambda s: add_candidate(s, "ceo"),
    "one page twice, other sentence": lambda s: add_candidate(s, "ceo", excerpt="another"),
    "retrieved by another build": lambda s: recandidate(
        s, "ceo", retrieved_at="2026-02-01T09:00:00+00:00"),
    "missing retrieval time": lambda s: recandidate(s, "ceo", retrieved_at=None),
    "value the rule did not select": lambda s: field(s, "ceo").update(value="Sam Ortiz"),
    "status the rule does not give": lambda s: field(s, "ceo").update(status="contested"),
    "known without citation": lambda s: field(s, "ceo").update(citations=[]),
    "other schema": lambda s: s.update(schema=5),
    "long dossier id": lambda s: dossier(s).update(dossier_id="d" * 65),
    "empty dossier id": lambda s: dossier(s).update(dossier_id=""),
    "long user id": lambda s: s["users"][0].update(user_id="u" * 65),
    "bad domain": lambda s: dossier(s).update(domain="A.test"),
    "building outcome": lambda s: dossier(s).update(outcome="building"),
    "never researched with values": lambda s: dossier(s).update(researched_at=None,
                                                                outcome="failed"),
    "bad timestamp": lambda s: dossier(s).update(researched_at="2026-03-01"),
    "negative spend": lambda s: dossier(s).update(spent_units=-1),
    "empty token": lambda s: s.update(tokens={"": "u_1"}),
    "empty key": lambda s: record(s).update(key=""),
    "long key": lambda s: record(s).update(key="k" * 256),
    "other method": lambda s: record(s).update(method="GET"),
    "other path": lambda s: record(s).update(path="/auth/login"),
    "bad fingerprint": lambda s: record(s).update(fingerprint="{"),
    "fingerprint for another domain": lambda s: record(s).update(
        fingerprint='{"domain": "b.test"}'),
    "response for another dossier": lambda s: record(s)["response"].update(dossier_id="d_2"),
    "response state": lambda s: record(s)["response"].update(state="done"),
}


def upgrade(exported: dict) -> dict:
    return export_document(import_document(exported))


class ImportTest(unittest.TestCase):
    def assert_upgrade_is_stable(self, upgraded):
        self.assertEqual(upgraded["state"]["schema"], 4)
        self.assertEqual(upgrade(upgraded), upgraded)

    def test_stage2_export_becomes_one_ready_build(self):
        upgraded = upgrade(document())
        self.assert_upgrade_is_stable(upgraded)
        record = dossier(upgraded["state"])
        [build] = record["builds"]
        self.assertEqual((build["time"], build["outcome"], build["spent_units"]),
                         (RESEARCHED, "ready", 7))
        self.assertEqual([v["url"] for v in build["versions"]], [CITATION["url"]])
        self.assertEqual(build["fields"]["executives"]["status"], "unknown")
        self.assertEqual([e["type"] for e in record["history"]["ceo"]], ["initial"])
        self.assertEqual(record["history"]["executives"], [])
        self.assertEqual(record["history"]["investors"], [])
        self.assertEqual(build["fields"]["investors"]["status"], "unknown")
        self.assertEqual(build["fields"]["ceo"]["origins"], ["a.test"])
        self.assertEqual(upgraded["state"]["changes"], [])

    def test_publication_date_in_utc_gives_true_from(self):
        exported = document()
        publish(exported["state"], "2026-01-02T01:00:00+02:00")
        record = dossier(upgrade(exported)["state"])
        self.assertEqual(record["history"]["ceo"][0]["true_from"], "2026-01-01")
        self.assertEqual(record["builds"][0]["fields"]["ceo"]["candidates"][0]["learned_at"],
                         RESEARCHED)

    def test_domain_still_starting_with_www_upgrades(self):
        self.assert_upgrade_is_stable(upgrade(document("www.a.test")))

    def test_one_page_may_support_two_values(self):
        exported = document()
        add_candidate(exported["state"], "ceo", value="Sam Ortiz")
        self.assert_upgrade_is_stable(upgrade(exported))

    def test_stage1_export_gains_one_candidate_per_cited_page(self):
        upgraded = upgrade(stage1_document())
        self.assert_upgrade_is_stable(upgraded)
        record = dossier(upgraded["state"])
        ceo = record["builds"][0]["fields"]["ceo"]
        self.assertEqual((ceo["value"], ceo["status"], ceo["true_from"]),
                         ("Dana Ruiz", "known", None))
        self.assertEqual(
            [(c["url"], c["excerpt"], c["kind"], c["published_at"], c["learned_at"])
             for c in ceo["candidates"]],
            [(CITATION["url"], "e", None, None, RESEARCHED),
             ("https://b.test/profile", "e", None, None, RESEARCHED)])
        self.assertEqual([c["selected"] for c in ceo["candidates"]], [True, False])

    def test_states_outside_the_model_are_rejected(self):
        import_document(document())  # control: only the mutation may cause a rejection
        for label, mutate in INVALID.items():
            with self.subTest(label):
                broken = copy.deepcopy(document())
                mutate(broken["state"])
                with self.assertRaises(ApiError) as caught:
                    import_document(broken)
                self.assertEqual((caught.exception.status, caught.exception.code),
                                 (422, "validation_failed"))


if __name__ == "__main__":
    unittest.main()
