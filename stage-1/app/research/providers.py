"""Every provider call of a build, made through web_router and charged by the §9 table.

A `Gateway` belongs to one build. Before each attempt it checks cancellation, the build's
age and that the attempt's cost still fits the budget. Each attempt is bounded in time and
the number of attempts is bounded, so every method returns.
"""

import asyncio
import os
import weakref
from dataclasses import dataclass

from web_router import AsyncWebRouter, ExtractFailedError, ProviderError, WebRouterError

from .support import FIELDS

PROVIDER = "nimble"
BUDGET = 80
SEARCH_COST = 1          # nimble search, depth lite
EXTRACT_COST = 1         # per URL requested, without render
RESEARCH_COST = 25       # when the run is started; collecting it is free
MAX_RESULTS = 10

# Seconds. A call is waited on for at least 30 s, and a build ends within 300 s: no call
# starts after START_CUTOFF and none is waited on longer than RESEARCH_TIMEOUT.
CALL_TIMEOUT = 60.0
RESEARCH_TIMEOUT = 90.0
START_CUTOFF = 180.0
CANCEL_POLL = 0.2
# The wait before each retry of a refused (free) attempt. A 429 usually clears after one
# second; the later waits are short so that a build still meets its 10 s bound when every
# call is refused three times.
RATE_LIMIT_WAITS = (1.05, 0.25, 0.25)
SERVER_ERROR_WAITS = (0.3, 0.6)
MAX_RETRY_AFTER = 10.0
CONCURRENT_CALLS = 16

RESEARCH_SCHEMA = {"type": "object", "properties": {
    field: {"type": "integer" if field in ("founded_year", "funding_total") else "string"}
    for field in FIELDS}}

_routers = weakref.WeakKeyDictionary()


def _router():
    """One router per event loop: its HTTP clients belong to the loop that made them."""
    loop = asyncio.get_running_loop()
    environment = (os.environ.get("NIMBLE_API_KEY"), os.environ.get("NIMBLE_BASE_URL"))
    cached = _routers.get(loop)
    if cached is None or cached[0] != environment:
        # The SDK's own retries are off: every attempt must pass the budget check and be
        # charged here.
        router = AsyncWebRouter(PROVIDER, provider_config={
            PROVIDER: {"max_retries": 0, "timeout": CALL_TIMEOUT}})
        cached = _routers[loop] = (environment, router)
    return cached[1]


class _Cancelled(Exception):
    """The build was cancelled while a call was in flight."""


@dataclass(frozen=True)
class Claim:
    """A research answer's claimed value for a field and one excerpt cited for it."""
    field: str
    value: object
    url: str
    excerpt: str


class Gateway:
    """One build's provider calls and spending."""

    def __init__(self, on_spend, cancelled):
        self._on_spend = on_spend
        self._cancelled = cancelled
        self._router = _router()
        self._slots = asyncio.Semaphore(CONCURRENT_CALLS)
        self._started = asyncio.get_running_loop().time()
        self._reserved = 0
        self.spent = 0
        self.succeeded = False

    async def search(self, query, *, retry_unanswered=False):
        """The URLs a lite search returns, or None when no attempt was answered."""
        response = await self._call(
            SEARCH_COST, retry_unanswered=retry_unanswered,
            attempt=lambda: self._router.search(
                query, search_depth="lite", max_results=MAX_RESULTS, data_apis=False))
        return None if response is None else [r.url for r in response.results if r.url]

    async def extract(self, url, *, keep=0):
        """The served text of a page, or None. `keep` units must stay unspent."""
        response = await self._call(
            EXTRACT_COST, keep=keep,
            attempt=lambda: self._router.extract(url, format="markdown", data_apis=False))
        if response is None or not response.documents:
            return None
        return response.documents[0].content

    async def research(self, domain):
        """The claims of one research run asking for all six fields."""
        query = f"Research the company at the domain {domain} and report: {', '.join(FIELDS)}"
        job = await self._call(
            RESEARCH_COST, counts_as_success=False,
            attempt=lambda: self._router.submit_research(query, output_schema=RESEARCH_SCHEMA))
        if job is None:
            return []
        # Collecting costs nothing, so only time and cancellation limit it.
        response = await self._call(
            0, timeout=RESEARCH_TIMEOUT, may_start_late=True,
            attempt=lambda: job.aresult(timeout=RESEARCH_TIMEOUT))
        return [] if response is None else _claims(response)

    async def _call(self, cost, *, attempt, keep=0, timeout=CALL_TIMEOUT,
                    retry_unanswered=False, counts_as_success=True, may_start_late=False):
        """The answer to a call, retried while that is allowed, or None.

        An attempt refused with an error status is free and retried after a wait. One
        that is never answered is charged in full, and retried once only on request.
        """
        refusals = 0
        while True:
            async with self._slots:
                if not self._may_start(cost + keep, may_start_late):
                    return None
                self._reserved += cost
                try:
                    answer = await self._watched(attempt(), timeout)
                except ExtractFailedError:
                    self._charge(cost)      # answered with no page: not refused
                    return None
                except ProviderError as error:
                    if error.status_code is not None:
                        waits = (RATE_LIMIT_WAITS if error.status_code == 429
                                 else SERVER_ERROR_WAITS if error.retryable else ())
                        if refusals >= len(waits):
                            return None
                        wait = max(waits[refusals],
                                   min(error.retry_after or 0, MAX_RETRY_AFTER))
                        refusals += 1
                    else:
                        self._charge(cost)  # timed out, or the connection failed
                        if not retry_unanswered:
                            return None
                        retry_unanswered, wait = False, 0
                except _Cancelled:
                    self._charge(cost)
                    return None
                except TimeoutError:
                    self._charge(cost)
                    return None
                except WebRouterError:
                    return None             # a request never sent, or a run not finished in time
                except Exception:  # noqa: BLE001  an answer the SDK could not read
                    self._charge(cost)
                    return None
                else:
                    self._charge(cost)
                    self.succeeded = self.succeeded or counts_as_success
                    return answer
                finally:
                    self._reserved -= cost
            await asyncio.sleep(wait)

    def _may_start(self, units, may_start_late):
        age = asyncio.get_running_loop().time() - self._started
        return (not self._cancelled()
                and (may_start_late or age < START_CUTOFF)
                and self.spent + self._reserved + units <= BUDGET)

    async def _watched(self, call, timeout):
        """Await a call, abandoning it on cancellation or after `timeout` seconds."""
        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout
        task = asyncio.ensure_future(call)
        try:
            while not (await asyncio.wait({task}, timeout=CANCEL_POLL))[0]:
                if self._cancelled():
                    raise _Cancelled
                if loop.time() >= deadline:
                    raise TimeoutError
            return task.result()
        finally:
            task.cancel()

    def _charge(self, cost):
        if cost:
            self.spent += cost
            self._on_spend(cost)


def _claims(response):
    values = response.structured if isinstance(response.structured, dict) else {}
    claims = []
    for citation in response.citations:
        field = (citation.field or "").removeprefix("$.")
        if field in FIELDS and values.get(field) is not None and citation.url:
            excerpts = citation.extra.get("excerpts") or [citation.snippet]
            claims += [Claim(field, values[field], citation.url, excerpt)
                       for excerpt in excerpts if isinstance(excerpt, str)]
    return claims
