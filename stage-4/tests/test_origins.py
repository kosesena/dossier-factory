"""Import accepts every origin a build or an upgrade can record, and no other.

Run from the stage folder with the requirements installed:
    python -m unittest discover -s tests
"""

import copy
import random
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
from app.requests import is_text
from app.research.lineage import is_emittable, origin_of, url_host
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


def rewrite_origin(node, old, new):
    """Replace an origin wherever it stands as one."""
    if isinstance(node, dict):
        for key, child in node.items():
            if key == "origin" and child == old:
                node[key] = new
            elif key == "origins":
                node[key] = sorted(new if o == old else o for o in child)
            else:
                rewrite_origin(child, old, new)
    elif isinstance(node, list):
        for child in node:
            rewrite_origin(child, old, new)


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


# What fuzzed hosts and origins are made of: pieces, not rules about them.
PIECES = ("a", "B", "o", "1", ".", "..", "www.", "-", "_", ":", "::", "[", "]", "@", "/",
          "?", "#", "\\", "%", "%25en0", "%EN0", " ", "\t", "\n", "\x00", "|", "<", '"',
          "ü", "İ", "ß", "。", "．", "：", "／", "\u00a0", "test", "fe80", "2001", "db8",
          "DB8", "xn--bcher-kva")


def fuzzed(seed, count):
    pick = random.Random(seed)
    return ["".join(pick.choice(PIECES) for _ in range(pick.randint(1, 7)))
            for _ in range(count)]


def mutations(origin):
    return (origin, origin.upper(), origin + ".", "." + origin, "www." + origin,
            f"[{origin}]", origin + "%en0", origin + "/x", " " + origin, origin + ":80")


class EmittedOriginsLoadTest(unittest.IsolatedAsyncioTestCase):
    async def test_every_fuzzed_url_host_and_header_domain_survives_the_service(self):
        emitted = {}  # one for each origin, with a page that gives it
        for number, written in enumerate(fuzzed(1, 20000)):
            url = f"https://p{number}.test/a"
            for origin in (await origin_for(f"Canonical: https://{written}/x", url),
                           await origin_for(f"First-Published-By: {written}.test", url),
                           await origin_for(f"Registrant: {written}.test", url)):
                emitted.setdefault(origin, url)
            own_page = f"https://{written}/p"
            if url_host(own_page):
                emitted.setdefault(url_host(own_page), own_page)
        self.assertGreater(len(emitted), 1000)
        versions = {}
        for number, (origin, url) in enumerate(emitted.items()):
            # A page has one origin, so each gets a page of its own.
            page = f"{url}?{number}" if url_host(url) == origin else (
                f"https://copy{number}.test/a")
            versions[page] = version(page, None, origin=origin, ceo="Lee Park")
        state = researched()
        record_ready(state, state.dossiers["a.test"], DAY.format(4), 1,
                     list(versions.values()))
        exported = export_document(state)
        imported = import_document(copy.deepcopy(exported))
        self.assertEqual(export_document(imported), exported)
        self.assertEqual(export_document(restarted(imported)), exported)


# Pages research has no host for; an upgrade keeps for each what it can read.
NO_HOST_PAGES = ("https://[fe80::1%25en0]/team", "https://A b.test/team")


def upgraded_from(url):
    """A stage-4 state upgraded from a stage-3 export with one candidate of this page."""
    old = State()
    old.add_user(User("u_1", "a@x.com", "A", DECOY_HASH))
    dossier = old.dossiers["a.test"] = Dossier("d_1", "a.test")
    record_ready(old, dossier, DAY.format(1), 1,
                 [version(url, None, origin="stand-in.test", ceo="Dana Ruiz")])
    return import_document(as_stage3(export_document(old)))


class AcceptedOriginsTest(unittest.TestCase):
    """Each export is rewritten consistently, so that only the origin's form decides."""

    def assert_accepts_only(self, exported, written, strings, allowed):
        for origin in strings:
            changed = copy.deepcopy(exported)
            rewrite_origin(changed, written, origin)
            try:
                import_document(copy.deepcopy(changed))
                status = 204
            except ApiError as error:
                status = error.status
            self.assertEqual(status, 204 if allowed(origin) else 422, repr(origin))

    def test_of_any_string_only_an_emittable_one_is_accepted(self):
        exported = export_document(researched())
        strings = [s for base in ["2001:db8::1", "fe80::1", "o.test", "a\\b.test",
                                  *fuzzed(2, 300)] for s in mutations(base)]
        strings += fuzzed(3, 3000) + ["", "\ud800.test"]
        self.assert_accepts_only(exported, "a.test", strings,
                                 lambda s: is_text(s) and is_emittable(s))
        self.assertTrue(any(map(is_emittable, filter(is_text, strings))))

    def test_a_page_without_a_host_may_also_have_its_own_upgrade_fallback(self):
        for url in NO_HOST_PAGES:
            with self.subTest(url):
                fallback = host_origin(url)
                self.assertFalse(url_host(url) or is_emittable(fallback))
                exported = export_document(upgraded_from(url))
                others = [host_origin(u) for u in NO_HOST_PAGES]
                strings = [*others, *mutations(fallback), *fuzzed(4, 500)]
                self.assert_accepts_only(
                    exported, fallback, strings,
                    lambda s: is_emittable(s) or s == fallback)

    def test_second_spellings_and_other_pages_fallbacks_are_rejected(self):
        exported = export_document(researched())
        self.assert_accepts_only(exported, "a.test", ["2001:db8::1"], lambda s: True)
        self.assert_accepts_only(
            exported, "a.test",
            ["2001:DB8::1", "fe80::1%en0", "fe80::1%EN0", "::1%", "O.test", "o.test.",
             "o.test/x", *map(host_origin, NO_HOST_PAGES)], lambda s: False)

    def test_a_zoned_address_upgrades_to_its_fallback_and_loads_after_a_restart(self):
        url = NO_HOST_PAGES[0]
        state = upgraded_from(url)
        self.assertEqual(origins_by_url(state), [(url, "fe80::1%25en0")])
        self.assertEqual(export_document(restarted(state)), export_document(state))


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
                rewrite_origin(broken, "a.test", bad)
                with self.assertRaises(ApiError) as caught:
                    import_document(broken)
                self.assertEqual((caught.exception.status, caught.exception.code),
                                 (422, "validation_failed"))

    def test_control_a_consistent_rewrite_to_another_domain_is_accepted(self):
        changed = export_document(researched())
        rewrite_origin(changed, "a.test", "owner.test")
        self.assertEqual(export_document(import_document(copy.deepcopy(changed))), changed)


if __name__ == "__main__":
    unittest.main()
