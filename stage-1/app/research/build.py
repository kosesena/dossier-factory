"""The build strategy: what to ask the providers, and each field's value from the evidence.

A build gathers in three stages and stops as soon as every field has a supported value,
because no further evidence could then change whether a field is known:

1. the search for the domain itself, and every page it returns, in full;
2. one search for each field still unknown, and every new page those return;
3. one research run, whose claims count only where their citations support them.

Searches are `lite` and each page is extracted once: whole pages for less than a `fast`
search costs. When a page cannot be extracted, the whole sentences of the snippet its search
served are still evidence. The price of the research run stays unspent until it is started.

A stage waits for the ones before it, so that it asks only for what is still unknown. When
slow refusals put the build behind, the stages not yet started run alongside instead: that
can cost more units, and loses no evidence to the time they would have waited.
"""

import asyncio
from dataclasses import dataclass
from itertools import chain, zip_longest

from .pages import as_excerpt, excerpts, is_header_line, prose_of, snippet_excerpts
from .providers import PROVIDER, Gateway
from .support import FIELDS, collapse, headcount_range, supported_value

MAX_CITATIONS = 10
FIELD_QUERIES = {
    "legal_name": "legal name registered name company register",
    "hq_city": "headquarters head office based in",
    "ceo": "chief executive CEO leadership team",
    "founded_year": "founded established incorporated",
    "headcount_range": "employees staff headcount people",
    "funding_total": "total funding raised investment",
}


@dataclass(frozen=True)
class BuildOutcome:
    ok: bool                    # False when no provider call succeeded, or on cancellation
    fields: dict[str, dict]     # all six fields in the API's shape


class Evidence:
    """The supporting excerpts gathered so far, per field and value, in gathering order."""

    def __init__(self, domain):
        self._domain = domain
        self._support = {field: {} for field in FIELDS}     # value -> {(url, excerpt): None}
        self._prose = {}                                    # url -> collapsed prose

    def add_page(self, url, text):
        self._prose[url] = collapse(prose_of(text))
        self._add_excerpts(url, excerpts(text))

    def add_snippet(self, url, snippet):
        """Evidence from the part of a page that a search served."""
        self._add_excerpts(url, snippet_excerpts(snippet))

    def _add_excerpts(self, url, candidates):
        for excerpt in candidates:
            for field in FIELDS:
                value = supported_value(excerpt, self._domain, field)
                if value is not None:
                    self._add(field, value, url, excerpt)

    def add_claim(self, claim):
        """Keep a research claim only when its citation supports the claimed value."""
        excerpt = as_excerpt(claim.excerpt)
        if excerpt is None or is_header_line(excerpt):
            return
        if claim.url in self._prose and excerpt not in self._prose[claim.url]:
            return
        value = supported_value(excerpt, self._domain, claim.field)
        if value is not None and _states(claim.value, claim.field, value):
            self._add(claim.field, value, claim.url, excerpt)

    def _add(self, field, value, url, excerpt):
        self._support[field].setdefault(value, {})[url, excerpt] = None

    def unknown(self):
        return [field for field in FIELDS if not self._support[field]]

    def fields(self):
        """Each field's value with the most supporting excerpts, the earliest on a tie."""
        return {field: self._field(self._support[field]) for field in FIELDS}

    @staticmethod
    def _field(by_value):
        if not by_value:
            return {"value": None, "status": "unknown", "citations": []}
        value = max(by_value, key=lambda v: len(by_value[v]))
        citations = [{"url": url, "excerpt": excerpt, "provider": PROVIDER}
                     for url, excerpt in list(by_value[value])[:MAX_CITATIONS]]
        return {"value": value, "status": "known", "citations": citations}


def _states(claimed, field, value):
    """Whether a research answer's claimed value is the value its citation supports."""
    written = collapse(str(claimed))
    if field in ("founded_year", "funding_total"):
        return written.replace(",", "") == str(value)
    if field == "headcount_range" and written.replace(",", "").isdecimal():
        return headcount_range(int(written.replace(",", ""))) == value
    return written == value


async def run_build(domain, *, on_spend, cancelled):
    """Research a normalised domain. Reports each charge to `on_spend` as it is made, and
    returns promptly once `cancelled()` is true."""
    gateway = Gateway(on_spend, cancelled)
    evidence = Evidence(domain)
    gathered = set()

    async def gather(searches):
        # Every search's best results come first, so a tight budget starves no search.
        snippets = {}
        for result in chain.from_iterable(zip_longest(*(found or () for found in searches))):
            if result is not None and result[0] not in gathered:
                snippets.setdefault(*result)
        gathered.update(snippets)
        texts = await asyncio.gather(*(gateway.extract(url) for url in snippets))
        for (url, snippet), text in zip(snippets.items(), texts):
            if text:
                evidence.add_page(url, text)
            else:
                evidence.add_snippet(url, snippet)

    async def search_domain():
        await gather([await gateway.search(domain, retry_unanswered=True)])

    async def search_unknown_fields():
        await gather(await asyncio.gather(
            *(gateway.search(f"{domain} {FIELD_QUERIES[field]}")
              for field in evidence.unknown())))

    async def research():
        for claim in await gateway.research(domain):
            evidence.add_claim(claim)

    async with asyncio.TaskGroup() as group:
        started = []
        for stage in (search_domain, search_unknown_fields, research):
            await gateway.wait_unless_behind(started)
            if evidence.unknown():
                started.append(group.create_task(stage()))
    return BuildOutcome(ok=gateway.succeeded and not cancelled(), fields=evidence.fields())
