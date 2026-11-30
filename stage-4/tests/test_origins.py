"""Import accepts every origin a build can record and nothing that is no host.

Run from the stage folder with the requirements installed:
    python -m unittest discover -s tests
"""

import copy
import unittest

from app.errors import ApiError
from app.history import record_ready
from app.origins import is_origin, recorded_origin
from app.research.lineage import origin_of
from app.snapshot import export_document, import_document
from test_history import DAY, researched, version, with_a_batch

PAGE = "https://copy.test/story"


async def origin_for(headers: str, url: str = PAGE) -> str:
    """The engine's origin for a page whose original no provider serves."""
    async def unserved(_url):
        return None

    return await origin_of(url, f"{headers}\n\nText.", "a.test", unserved)


# Core's shapes of a host, as an unserved Canonical's or as the page's own.
HOSTS = ("o.test", "WWW.O.Test.", "www.www.o.test", "o.test..", "localhost", "a_b.test",
         "127.0.0.1", "[::1]", "[fe80::1%25en0]", "user:pw@o.test:8443", "bücher.test",
         "a%20b.test", "a|b.test", "a\\b.test", "a<b>.test", 'a"b.test', "-", "..", "[",
         "a]b", "x[y]z")


class EngineOriginsTest(unittest.IsolatedAsyncioTestCase):
    async def test_every_host_shape_the_engine_emits_is_accepted_as_recorded(self):
        news = "https://news.test/a"
        for host in HOSTS:
            for url, headers in ((news, f"Canonical: https://{host}/x"),
                                 (f"https://{host}/p", "Kind: news")):
                with self.subTest(host=host, url=url):
                    try:
                        emitted = await origin_for(headers, url)
                    except ValueError:  # no URL at all: the engine never reads such a page
                        continue
                    recorded = recorded_origin(emitted, url)
                    self.assertTrue(is_origin(recorded, url), recorded)
                    # Only a stray trailing dot (D4-10) makes the record differ.
                    if not emitted.endswith("."):
                        self.assertEqual(recorded, emitted)

    async def test_every_origin_a_build_can_record_is_accepted(self):
        cases = [("Registrant: WWW.Owner.test.", PAGE), ("Kind: news", PAGE),
                 ("First-Published-By: first.test", PAGE), ("Kind: own", PAGE),
                 ("Canonical: https://WWW.Original.test./a", PAGE),
                 ("Canonical: http://localhost:8080/a", PAGE),
                 ("Canonical: http://under_score.test/a", PAGE),
                 ("Canonical: http://[2001:db8::1]/a", PAGE),
                 ("Canonical: http://user@192.0.2.7/a", PAGE),
                 ("Canonical: https://www.www.deep.test/a", PAGE),
                 ("Registrant: not a domain", PAGE),
                 ("Kind: news", "https://under_score.test/b")]
        for headers, url in cases:
            with self.subTest(headers=headers, url=url):
                origin = await origin_for(headers, url)
                self.assertTrue(is_origin(origin, url), origin)


def with_investors() -> dict:
    """An export with a batch, one confirmed investor and one named by a single source."""
    state = with_a_batch()
    own = version("https://a.test/i", None, investor="Bluebird Capital")
    news = version("https://news.test/i", None, investor="Northwind Ventures")
    news["candidates"][0]["kind"] = "news"
    record_ready(state, state.dossiers["a.test"], DAY.format(4), 1, [own, news])
    return export_document(state)


def last_fields(content):
    return content["dossiers"][0]["builds"][-1]["fields"]


def select_both_investors(content):
    investors = last_fields(content)["investors"]
    investors["value"] = ["Bluebird Capital", "Northwind Ventures"]
    for candidate in investors["candidates"]:
        candidate["selected"] = True


# Each contradicts what the rest of the export gives.
DERIVED = {
    "origins not those of the candidates":
        lambda c: last_fields(c)["investors"].update(origins=["a.test", "other.test"]),
    "corroborated flipped":
        lambda c: last_fields(c)["investors"].update(corroborated=True),
    "corroborated_since without two origins":
        lambda c: last_fields(c)["investors"].update(corroborated_since=DAY.format(4)),
    "investor member without qualifying candidates": select_both_investors,
    "unconfirmed investor marked selected":
        lambda c: [x.update(selected=True) for x in last_fields(c)["investors"]["candidates"]],
    "batch spent over its budget": lambda c: c["batches"][0].update(spent_units=101),
    "batch budget out of range": lambda c: c["batches"][0].update(budget_units=100001),
    "batch of an unknown user": lambda c: c["batches"][0].update(user_id="u_9"),
}


class ImportDerivedTest(unittest.TestCase):
    def test_what_follows_from_the_export_must_be_what_it_says(self):
        exported = with_investors()
        import_document(copy.deepcopy(exported))  # control
        for label, mutate in DERIVED.items():
            with self.subTest(label):
                broken = copy.deepcopy(exported)
                mutate(broken["state"])
                with self.assertRaises(ApiError) as caught:
                    import_document(broken)
                self.assertEqual(caught.exception.status, 422)


class RecordedOriginTest(unittest.TestCase):
    def test_whatever_page_text_leads_to_the_saved_state_still_loads(self):
        # Hosts a hostile or broken Canonical line could give, and an empty one.
        for engine_origin in ("a.test..", "a/b", "[v1.a:b]", "x:y", "..", ""):
            with self.subTest(engine_origin):
                state = researched()
                record_ready(state, state.dossiers["a.test"], DAY.format(4), 1, [
                    version("https://a.test/p", None, origin=engine_origin or ".",
                            ceo="Lee Park")])
                exported = export_document(state)
                self.assertEqual(
                    export_document(import_document(copy.deepcopy(exported))), exported)


class ImportOriginTest(unittest.TestCase):
    def test_an_origin_that_is_no_host_is_rejected_everywhere_it_is_written(self):
        exported = export_document(researched())
        for bad in ("not/a/domain", "http://a.test", "a.test/path", "two words", "A.test",
                    "user@a.test", "a.test:80", "other.test.", ""):
            with self.subTest(bad):
                broken = copy.deepcopy(exported)
                # Consistently, so that only the origin's shape can reject it.
                self._rewrite(broken, "a.test", bad)
                with self.assertRaises(ApiError) as caught:
                    import_document(broken)
                self.assertEqual((caught.exception.status, caught.exception.code),
                                 (422, "validation_failed"))

    def test_control_a_consistent_rewrite_to_another_domain_is_accepted(self):
        changed = export_document(researched())
        self._rewrite(changed, "a.test", "owner.test")
        self.assertEqual(export_document(import_document(copy.deepcopy(changed))), changed)

    def _rewrite(self, node, old, new):
        """Replace an origin wherever it stands as one."""
        if isinstance(node, dict):
            for key, child in node.items():
                if key == "origin" and child == old:
                    node[key] = new
                elif key == "origins":
                    node[key] = sorted(new if o == old else o for o in child)
                else:
                    self._rewrite(child, old, new)
        elif isinstance(node, list):
            for child in node:
                self._rewrite(child, old, new)


if __name__ == "__main__":
    unittest.main()
