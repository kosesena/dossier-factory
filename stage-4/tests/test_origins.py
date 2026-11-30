"""Import accepts every origin a build can record and nothing that is no host.

Run from the stage folder with the requirements installed:
    python -m unittest discover -s tests
"""

import copy
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from app.clock import Clock
from app.errors import ApiError
from app.history import record_ready
from app.passwords import DECOY_HASH
from app.origins import host_origin, is_origin
from app.research import providers, run_build
from app.research.lineage import origin_of, url_host
from app.snapshot import export_document, import_document
from app.state import Dossier, State, User
from app.storage import Store
from test_history import DAY, as_stage3, researched, version, with_a_batch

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


def restarted(state):
    """The state as a service reads it again from disk after saving it."""
    with tempfile.TemporaryDirectory() as directory:
        Store(Path(directory), Clock()).replace(state)
        return Store(Path(directory), Clock()).state


def origins_by_url(state):
    candidates = state.dossiers["a.test"].fields["ceo"]["candidates"]
    return [(c["url"], c["origin"]) for c in candidates]


async def build_over(urls):
    """A build whose searches find these pages. Returns it and the URLs it asked for."""
    text = "Acme Robotics was founded in 2015."
    asked = []

    async def search(query, **_):
        return SimpleNamespace(
            results=[SimpleNamespace(url=url, content=text) for url in urls])

    async def extract(url, **_):
        asked.append(url)
        return SimpleNamespace(documents=[SimpleNamespace(content=text)])

    async def submit_research(query, **_):
        async def aresult(timeout):
            return SimpleNamespace(structured={}, citations=[])
        return SimpleNamespace(aresult=aresult)

    router = SimpleNamespace(search=search, extract=extract,
                             submit_research=submit_research)
    with mock.patch.object(providers, "_router", lambda: router), \
            mock.patch.object(providers, "_loop_routers", lambda: None):
        outcome = await run_build("acme-robotics.test", on_spend=lambda _units: None,
                                  cancelled=lambda: False)
    return outcome, asked


class EngineOriginsTest(unittest.IsolatedAsyncioTestCase):
    async def test_a_build_never_reads_a_page_whose_url_has_no_usable_host(self):
        unusable = [url for url in (f"https://{host}/p" for host in HOSTS)
                    if not url_host(url)]
        self.assertTrue(unusable)
        usable = "https://news.test/a"
        outcome, asked = await build_over([*unusable, usable])
        self.assertEqual(asked, [usable])
        self.assertEqual([v["url"] for v in outcome.versions], [usable])

    async def test_every_host_shape_the_engine_emits_is_stored_unchanged(self):
        news = "https://news.test/a"
        for host in HOSTS:
            for url, headers in ((news, f"Canonical: https://{host}/x"),
                                 (f"https://{host}/p", "Kind: news")):
                if not url_host(url):  # never read: see the test above
                    continue
                with self.subTest(host=host, url=url):
                    emitted = await origin_for(headers, url)
                    state = researched()
                    record_ready(state, state.dossiers["a.test"], DAY.format(4), 1,
                                 [version(url, None, origin=emitted, ceo="Lee Park")])
                    self.assertEqual(origins_by_url(state), [(url, emitted)])
                    exported = export_document(state)
                    imported = import_document(copy.deepcopy(exported))
                    self.assertEqual(export_document(imported), exported)
                    self.assertEqual(export_document(restarted(imported)), exported)

    async def test_copies_of_one_unserved_original_stay_one_source(self):
        for original, host in (("https://a\\b.test/x", "a\\b.test"),
                               ("https://o.test../x", "o.test")):
            with self.subTest(original):
                pages = ("https://news.test/a", "https://wire.test/b")
                versions = [version(url, None, ceo="Lee Park",
                                    origin=await origin_for(f"Canonical: {original}", url))
                            for url in pages]
                state = researched()
                record_ready(state, state.dossiers["a.test"], DAY.format(4), 1, versions)
                ceo = restarted(state).dossiers["a.test"].fields["ceo"]
                self.assertEqual([c["origin"] for c in ceo["candidates"]], [host, host])
                self.assertEqual((ceo["origins"], ceo["corroborated"]), ([host], False))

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


class UpgradedOriginTest(unittest.IsolatedAsyncioTestCase):
    async def test_an_imported_and_a_new_candidate_of_one_host_share_its_origin(self):
        old = State()
        old.add_user(User("u_1", "a@x.com", "A", DECOY_HASH))
        dossier = old.dossiers["a.test"] = Dossier("d_1", "a.test")
        record_ready(old, dossier, DAY.format(1), 1, [
            version("https://X.test./team", None, origin="x.test", ceo="Dana Ruiz")])
        state = import_document(as_stage3(export_document(old)))
        new_url = "https://x.test/news"
        record_ready(state, state.dossiers["a.test"], DAY.format(2), 1, [
            version(new_url, None, ceo="Dana Ruiz",
                    origin=await origin_for("Kind: news", new_url)),
            version("https://X.test./team", None, ceo="Dana Ruiz",
                    origin=await origin_for("Kind: news", "https://X.test./team"))])
        ceo = restarted(state).dossiers["a.test"].fields["ceo"]
        self.assertEqual((ceo["origins"], ceo["corroborated"]), (["x.test"], False))

    def test_a_url_research_has_no_host_for_keeps_what_can_be_read(self):
        for url, expected in (("https://WWW.A b.test./p", "a b.test"),
                              ("https://[/p", "https://[/p")):
            with self.subTest(url):
                self.assertEqual(url_host(url), "")
                self.assertEqual(host_origin(url), expected)
                self.assertTrue(is_origin(expected, url))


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
