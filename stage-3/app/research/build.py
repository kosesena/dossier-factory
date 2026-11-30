"""The build strategy: which pages to read, and each field's candidates from their text.

1. At once: the search for the domain itself, one search per field, a few more in the
   wording pages use to state a fact, and one research run. No search is spent on the
   executive titles: on the sample corpus they added no candidate, and their price buys
   one more page.
2. The pages they point to are read as a browser shows them (a rendered extract), best
   first, for as long as the 80 units last: pages a research claim cites, then the
   company's own, then pages whose snippet states something about a field, then pages
   whose snippet may be hiding something, then all the others.
3. Every value a page's text supports is one candidate of its field, or of its executive
   title. A research claim, only ever about the six fields, adds one where its citation
   supports the claimed value and the cited page shows it.
4. Every page read makes one page version, with or without candidates.

No page is left out by choice: a browser may show what no snippet does. The order decides
only which pages the units reach when there are more than they pay for.
"""

import asyncio
import re
from dataclasses import dataclass
from itertools import chain, zip_longest
from urllib.parse import urlsplit

from .pages import (
    as_excerpt,
    excerpts,
    kind_of,
    normalised_host,
    prose_of,
    published_at,
    true_from,
)
from .providers import PROVIDER, Gateway, Research
from .selection import select, select_executives
from .support import (
    EXECUTIVE_TITLES,
    FIELDS,
    STATEMENTS,
    collapse,
    company_name,
    headcount_range,
    supported_value,
)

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
# The order pages are read in.
CITED, OWN, STATES, MAY_HIDE, NOTHING = range(5)


@dataclass(frozen=True)
class BuildOutcome:
    ok: bool                    # False when no provider call succeeded, or on cancellation
    fields: dict[str, dict]     # all seven fields in the API's shape
    versions: list[dict]        # a page version for every URL whose text the build got


class Candidates:
    """What the pages read in one build support: one candidate per field (or executive
    title), value and page, with the page's first supporting sentence."""

    def __init__(self, domain):
        self._domain = domain
        self._pages = {}                # url -> (what its candidates share, collapsed prose)
        self._found = {}                # (url, field or title, value) -> candidate

    def add_page(self, url, text):
        shared = {"url": url, "provider": PROVIDER,
                  "kind": kind_of(text, url, self._domain),
                  "published_at": published_at(text), "true_from": true_from(text)}
        self._pages[url] = shared, collapse(prose_of(text))
        for excerpt in excerpts(text):
            for name in (*FIELDS, *EXECUTIVE_TITLES):
                value = supported_value(excerpt, self._domain, name)
                if value is not None:
                    self._add(url, name, value, excerpt)

    def add_claim(self, claim):
        """A research claim's candidate, if the cited page was read and shows its citation."""
        excerpt = as_excerpt(claim.excerpt)
        if (excerpt is None or claim.url not in self._pages
                or excerpt not in self._pages[claim.url][1]):
            return
        value = supported_value(excerpt, self._domain, claim.field)
        if value is not None and _states(claim.value, claim.field, value):
            self._add(claim.url, claim.field, value, excerpt)

    def _add(self, url, name, value, excerpt):
        label = {"title": name} if name in EXECUTIVE_TITLES else {}
        self._found.setdefault((url, name, value), {
            "field": "executives" if label else name, **label, "value": value,
            "excerpt": excerpt, **self._pages[url][0]})

    def fields(self):
        by_field = {name: [] for name in (*FIELDS, "executives")}
        for candidate in self._found.values():
            by_field[candidate["field"]].append(
                {key: value for key, value in candidate.items() if key != "field"})
        return {**{name: select(by_field[name]) for name in FIELDS},
                "executives": select_executives(by_field["executives"])}

    def versions(self):
        """One version for each page read, in the order read."""
        found = {url: [] for url in self._pages}
        for (url, _, _), candidate in self._found.items():
            found[url].append(candidate)
        return [{"url": url, "true_from": shared["true_from"], "candidates": found[url]}
                for url, (shared, _) in self._pages.items()]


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


def reading_order(searches, domain, cited):
    """Every URL to read, best first; among equals, every search's best results first."""
    snippets = {}
    for result in chain.from_iterable(zip_longest(*searches)):
        if result is not None:
            snippets.setdefault(result[0], []).append(result[1])
    for url in cited:
        snippets.setdefault(url, [])
    classes = {url: reading_class(url, found, domain, cited) for url, found in snippets.items()}
    return sorted(filter(_fetchable, snippets), key=classes.get)


def _fetchable(url):
    return urlsplit(url).scheme in ("http", "https")


async def run_build(domain, *, on_spend, cancelled):
    """Research a normalised domain, and return promptly once `cancelled()` is true. Every
    call's price goes to `on_spend` before the call is sent; a negative amount takes it
    back when the provider refuses the call. The amounts' sum is what the build spent."""
    gateway = Gateway(on_spend, cancelled)
    async with asyncio.TaskGroup() as group:
        # Started first, so that its price is the first reserved.
        research = group.create_task(gateway.research(domain))
        searches = [group.create_task(gateway.search(domain, retry_unanswered=True))]
        searches += [group.create_task(gateway.search(f"{domain} {terms}"))
                     for terms in (*FIELD_QUERIES.values(), *WORDING_QUERIES)]
    answer: Research = research.result()
    urls = reading_order([task.result() for task in searches], domain, set(answer.cited))
    texts = await asyncio.gather(*(gateway.render(url) for url in urls))
    candidates = Candidates(domain)
    for url, text in zip(urls, texts):
        if text:
            candidates.add_page(url, text)
    for claim in answer.claims:
        candidates.add_claim(claim)
    return BuildOutcome(ok=gateway.succeeded and not cancelled(), fields=candidates.fields(),
                        versions=candidates.versions())
