"""Import accepts what the service exports and rejects states outside the model (§10).

Run from the stage folder with the requirements installed:
    python -m unittest discover -s tests
"""

import copy
import unittest

from app.errors import ApiError
from app.passwords import DECOY_HASH
from app.snapshot import export_document, import_document

CITATION = {"url": "https://a.test/about", "excerpt": "e", "provider": "nimble"}
VALUES = {"legal_name": "A, Inc.", "hq_city": "Lisbon", "ceo": "Dana Ruiz",
          "founded_year": 2014, "headcount_range": "51-200", "funding_total": 0}


def document(domain="a.test") -> dict:
    """A state with one researched dossier and both kinds of idempotency record."""
    response = {"dossier_id": "d_1", "domain": domain, "state": "building"}
    return {"track": "dossier", "format_version": 1, "state": {
        "users": [{"user_id": "u_1", "email": "a@x.com", "display_name": "A",
                   "password_hash": DECOY_HASH}],
        "tokens": {"token": "u_1"},
        "dossiers": [{"dossier_id": "d_1", "domain": domain, "outcome": "ready",
                      "researched_at": "2026-03-01T09:00:00+00:00", "spent_units": 7,
                      "fields": {name: {"value": value, "status": "known",
                                        "citations": [dict(CITATION)]}
                                 for name, value in VALUES.items()}}],
        "idempotency": [
            {"user_id": "u_1", "method": "POST", "path": "/dossiers", "key": "k",
             "fingerprint": f'{{"domain": "WWW.{domain}"}}', "response": response},
            {"user_id": "u_1", "method": "POST", "path": f"/dossiers/www.{domain}/refresh",
             "key": "k", "fingerprint": "{}", "response": response},
        ],
    }}


def dossier(state):
    return state["dossiers"][0]


def field(state, name):
    return dossier(state)["fields"][name]


def record(state):
    return state["idempotency"][0]


INVALID = {
    "headcount outside enum": lambda s: field(s, "headcount_range").update(value="invalid-range"),
    "year below 1800": lambda s: field(s, "founded_year").update(value=1700),
    "year above 2099": lambda s: field(s, "founded_year").update(value=2100),
    "negative funding": lambda s: field(s, "funding_total").update(value=-1),
    "boolean funding": lambda s: field(s, "funding_total").update(value=True),
    "empty string value": lambda s: field(s, "ceo").update(value=""),
    "padded string value": lambda s: field(s, "hq_city").update(value=" Lisbon"),
    "empty excerpt": lambda s: field(s, "legal_name")["citations"][0].update(excerpt=""),
    "long excerpt": lambda s: field(s, "legal_name")["citations"][0].update(excerpt="e" * 501),
    "empty url": lambda s: field(s, "legal_name")["citations"][0].update(url=""),
    "unknown provider": lambda s: field(s, "ceo")["citations"][0].update(provider="other"),
    "known without citation": lambda s: field(s, "ceo").update(citations=[]),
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


class ImportTest(unittest.TestCase):
    def test_valid_document_round_trips(self):
        self.assertEqual(export_document(import_document(document())), document())

    def test_domain_still_starting_with_www_round_trips(self):
        # A request for `www.www.a.test` is stored as `www.a.test`.
        exported = document("www.a.test")
        self.assertEqual(export_document(import_document(exported)), exported)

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
