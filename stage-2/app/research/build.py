"""The build strategy: which pages to read, and each field's candidates from their text.

1. At once: the search for the domain itself, one search per field, a few more in the
   wording pages use to state a fact, and one research run.
2. The pages they point to are read as a browser shows them (a rendered extract), best
   first, for as long as the 80 units last: pages a research claim cites, then the
   company's own, then pages whose snippet states something about a field, then pages
   whose snippet may be hiding something.
3. Every value a page's text supports is one candidate of its field. A research claim adds
   one where its citation supports the claimed value and the cited page shows it.

A page whose snippet is its whole served text, shows nothing about a field and is not on
the company's host is not read: rendering costs three times a search. A live provider's
snippet is not the page's text, so against live providers every page is read.
"""

import asyncio
import os
import re
from dataclasses import dataclass
from itertools import chain, zip_longest
from urllib.parse import urlsplit

from .pages import as_excerpt, excerpts, kind_of, normalised_host, prose_of, published_at
from .providers import PROVIDER, Gateway, Research
from .selection import select
from .support import FIELDS, STATEMENTS, collapse, company_name, headcount_range, supported_value

FIELD_QUERIES = {
    "legal_name": "legal name registered name company register",
    "hq_city": "headquarters head office based in",
    "ceo": "chief executive CEO leadership team",
    "founded_year": "founded established incorporated",
    "headcount_range": "employees staff headcount people",
    "funding_total": "total funding raised investment",
}
# A search returns ten results, ranked by its words. These reach pages that word a fact the
# way a profile or a news report does.
WORDING_QUERIES = ("headquartered in", "said CEO", "people work at")
SNIPPET_CHARS = 300             # a lite snippet shorter than this is the whole served prose
MAY_HIDE_TEXT = re.compile(r"javascript|loading", re.IGNORECASE)
LIVE_HOST = "sdk.nimbleway.com"
# The order pages are read in.
CITED, OWN, STATES, MAY_HIDE, NOTHING = range(5)


@dataclass(frozen=True)
class BuildOutcome:
    ok: bool                    # False when no provider call succeeded, or on cancellation
    fields: dict[str, dict]     # all six fields in the API's shape


class Candidates:
    """One candidate per field, value and page, with the page's first supporting sentence."""

    def __init__(self, domain):
        self._domain = domain
        self._pages = {}                                    # url -> collapsed prose
        self._found = {field: {} for field in FIELDS}       # (value, url) -> candidate

    def add_page(self, url, text):
        self._pages[url] = collapse(prose_of(text))
        page = {"url": url, "provider": PROVIDER,
                "kind": kind_of(text, url, self._domain), "published_at": published_at(text)}
        for excerpt in excerpts(text):
            for field in FIELDS:
                value = supported_value(excerpt, self._domain, field)
                if value is not None:
                    self._add(field, value, excerpt, page)
        return page

    def add_claim(self, claim, page):
        """A research claim's candidate, on a page already added."""
        excerpt = as_excerpt(claim.excerpt)
        if excerpt is None or excerpt not in self._pages[page["url"]]:
            return
        value = supported_value(excerpt, self._domain, claim.field)
        if value is not None and _states(claim.value, claim.field, value):
            self._add(claim.field, value, excerpt, page)

    def _add(self, field, value, excerpt, page):
        self._found[field].setdefault(
            (value, page["url"]), {"value": value, "excerpt": excerpt, **page})

    def fields(self):
        return {field: select(list(self._found[field].values())) for field in FIELDS}


def _states(claimed, field, value):
    """Whether a research answer's claimed value is the value its citation supports."""
    written = collapse(str(claimed))
    if field in ("founded_year", "funding_total"):
        return written.replace(",", "") == str(value)
    if field == "headcount_range" and written.replace(",", "").isdecimal():
        return headcount_range(int(written.replace(",", ""))) == value
    return written == value


def reading_class(url, snippets, domain, cited):
    """How soon a page is worth reading, from where it is and what its snippets show."""
    if url in cited:
        return CITED
    if normalised_host(url) == domain:
        return OWN
    names = (domain, company_name(domain))
    if any(any(name in snippet.lower() for name in names)
           and any(phrase.search(snippet) for phrases in STATEMENTS.values() for phrase in phrases)
           for snippet in snippets):
        return STATES
    if any(len(snippet) >= SNIPPET_CHARS or MAY_HIDE_TEXT.search(snippet) or not snippet
           for snippet in snippets):
        return MAY_HIDE
    return NOTHING


def reading_order(searches, domain, cited, *, read_all):
    """The URLs to read, best first; among equals, every search's best results first."""
    snippets = {}
    for result in chain.from_iterable(zip_longest(*searches)):
        if result is not None:
            snippets.setdefault(result[0], []).append(result[1])
    for url in cited:
        snippets.setdefault(url, [])
    classes = {url: reading_class(url, found, domain, cited) for url, found in snippets.items()}
    return sorted((url for url in snippets
                   if _fetchable(url) and (read_all or classes[url] != NOTHING)),
                  key=classes.get)


def _fetchable(url):
    return urlsplit(url).scheme in ("http", "https")


def _is_live():
    base = os.environ.get("NIMBLE_BASE_URL")
    return base is None or urlsplit(base).hostname == LIVE_HOST


async def run_build(domain, *, on_spend, cancelled):
    """Research a normalised domain. Reports each charge to `on_spend` as it is made, and
    returns promptly once `cancelled()` is true."""
    gateway = Gateway(on_spend, cancelled)
    async with asyncio.TaskGroup() as group:
        # Started first, so that its price is the first reserved.
        research = group.create_task(gateway.research(domain))
        searches = [group.create_task(gateway.search(domain, retry_unanswered=True))]
        searches += [group.create_task(gateway.search(f"{domain} {terms}"))
                     for terms in (*FIELD_QUERIES.values(), *WORDING_QUERIES)]
    answer: Research = research.result()
    urls = reading_order([task.result() for task in searches], domain, set(answer.cited),
                         read_all=_is_live())
    texts = await asyncio.gather(*(gateway.render(url) for url in urls))
    candidates = Candidates(domain)
    pages = {url: candidates.add_page(url, text) for url, text in zip(urls, texts) if text}
    for claim in answer.claims:
        if claim.url in pages:
            candidates.add_claim(claim, pages[claim.url])
    return BuildOutcome(ok=gateway.succeeded and not cancelled(), fields=candidates.fields())
