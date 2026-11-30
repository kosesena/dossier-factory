"""Every provider call of a build, made through web_router and charged by the §9 table.

A `Gateway` belongs to one build. Before each attempt, and before waiting to retry one,
it checks cancellation, the build's age and that the attempt's cost still fits the budget.
Each attempt is bounded in time and the number of attempts is bounded, so every method
returns.
"""

import asyncio
import contextlib
import itertools
import os
import weakref
from dataclasses import dataclass
from urllib.parse import urlsplit

# The SDK imports its resources on a client's first use of them: about 0.1 s that would
# count as the provider's time.
import nimble_python.resources  # noqa: F401
from web_router import (
    AsyncWebRouter,
    ConfigurationError,
    ExtractFailedError,
    ProviderError,
    WebRouterError,
)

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
# A build whose calls each answer within one second must end within 10 s. Without a
# refusal its few sequential requests do. Once a call has been refused, while every answer
# so far has been that quick, nothing starts that could not finish by PROMPT_END at the
# slowest pace seen. A slower answer lifts this limit, and it never applies to the live
# providers. What is measured includes our own overhead (up to 0.14 s seen on a busy first
# build), so PROMPT_ANSWER allows for it, and a prompt provider's pace is never taken to be
# over ONE_SECOND.
PROMPT_ANSWER = 1.25
ONE_SECOND = 1.0
PROMPT_END = 9.5
# From this pace on, refusals can leave too little time to run the stages one after another,
# so the build falls behind: its remaining stages start at once, and its retries wait only
# QUICK_WAIT. The slow answers already space the attempts out, and even a search followed
# by its extract, each refused three times at one second, then fits in the bound.
SLOW_PACE = 0.3
QUICK_WAIT = 0.05
LIVE_HOST = "sdk.nimbleway.com"
RESEARCH_REQUESTS = 3    # create the run, read its status, fetch its result
COLLECT_REQUESTS = 2
# The wait before each retry of a refused (free) attempt, unless the build is behind. A 429
# usually clears after one second; the later waits are short. A provider's Retry-After is
# honoured either way.
RATE_LIMIT_WAITS = (1.05, 0.25, 0.25)
SERVER_ERROR_WAITS = (0.3, 0.6)
MAX_RETRY_AFTER = 10.0
CONCURRENT_CALLS = 16    # per build
# A router's connection pool matches every waiting request against every connection, so one
# pool shared by many builds spends a whole core on that. Attempts are spread over several.
ROUTERS = 16

RESEARCH_SCHEMA = {"type": "object", "properties": {
    field: {"type": "integer" if field in ("founded_year", "funding_total") else "string"}
    for field in FIELDS}}

_routers = weakref.WeakKeyDictionary()


def _router():
    """The next of the running event loop's routers."""
    return next(_loop_routers())


def _loop_routers():
    """An endless round of routers, built once per event loop: their HTTP clients belong
    to it."""
    loop = asyncio.get_running_loop()
    environment = (os.environ.get("NIMBLE_API_KEY"), os.environ.get("NIMBLE_BASE_URL"))
    cached = _routers.get(loop)
    if cached is None or cached[0] != environment:
        routers = [_new_router() for _ in range(ROUTERS)]
        cached = _routers[loop] = (environment, itertools.cycle(routers))
    return cached[1]


def _new_router():
    # The SDK's own retries are off: every attempt must pass the budget check and be
    # charged here.
    router = AsyncWebRouter(PROVIDER, provider_config={
        PROVIDER: {"max_retries": 0, "timeout": CALL_TIMEOUT}})
    # Clients are otherwise built inside a router's first calls. That time would count as
    # the provider's, and could make a prompt provider look slow.
    router.warmup()
    with contextlib.suppress(ConfigurationError):     # without a key, each call fails
        router.get_research_provider(PROVIDER)
    return router


def _is_live():
    base = os.environ.get("NIMBLE_BASE_URL")
    return base is None or urlsplit(base).hostname == LIVE_HOST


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
        self._slots = asyncio.Semaphore(CONCURRENT_CALLS)
        self._started = asyncio.get_running_loop().time()
        _loop_routers()                     # built here, outside any call's measured time
        self._reserved = RESEARCH_COST      # held for the research run until it is started
        self._live = _is_live()
        self._slowest = 0.0                 # seconds the slowest request took
        self._refused = False
        self._behind = asyncio.Event()
        self.spent = 0
        self.succeeded = False

    async def wait_unless_behind(self, tasks):
        """Wait until the tasks have finished, or only until the build falls behind."""
        if tasks:
            waits = {asyncio.ensure_future(asyncio.wait(tasks)),
                     asyncio.ensure_future(self._behind.wait())}
            try:
                await asyncio.wait(waits, return_when=asyncio.FIRST_COMPLETED)
            finally:
                for wait in waits:
                    wait.cancel()

    async def search(self, query, *, retry_unanswered=False):
        """The (URL, snippet) of each result of a lite search, or None when no attempt
        was answered."""
        response = await self._call(
            SEARCH_COST, retry_unanswered=retry_unanswered,
            attempt=lambda: _router().search(
                query, search_depth="lite", max_results=MAX_RESULTS, data_apis=False))
        if response is None:
            return None
        return [(result.url, result.content or "") for result in response.results if result.url]

    async def extract(self, url):
        """The served text of a page, or None."""
        response = await self._call(
            EXTRACT_COST,
            attempt=lambda: _router().extract(url, format="markdown", data_apis=False))
        if response is None or not response.documents:
            return None
        return response.documents[0].content

    async def research(self, domain):
        """The claims of one research run asking for all six fields. A build starts at
        most one, paid for from the units held for it."""
        query = f"Research the company at the domain {domain} and report: {', '.join(FIELDS)}"
        job = await self._call(
            RESEARCH_COST, held=True, requests=RESEARCH_REQUESTS, counts_as_success=False,
            attempt=lambda: _router().submit_research(query, output_schema=RESEARCH_SCHEMA))
        self._reserved -= RESEARCH_COST
        if job is None:
            return []
        # Collecting costs nothing, so only time and cancellation limit it.
        response = await self._call(
            0, timeout=RESEARCH_TIMEOUT, collecting=True,
            attempt=lambda: job.aresult(timeout=RESEARCH_TIMEOUT))
        return [] if response is None else _claims(response)

    async def _call(self, cost, *, attempt, held=False, timeout=CALL_TIMEOUT,
                    retry_unanswered=False, counts_as_success=True, requests=1,
                    collecting=False):
        """The answer to a call, retried while that is allowed, or None.

        An attempt refused with an error status is free and retried after a wait. One
        that is never answered is charged in full, and retried once only on request.
        `requests` is how many provider requests in a row the call takes. Collecting a
        run already paid for is not held back by the build's age, only its retries are
        held to the 10 s bound. A `held` cost is already reserved.
        """
        unreserved = 0 if held else cost
        loop = asyncio.get_running_loop()
        refusals = 0
        ahead = 0 if collecting else requests
        while True:
            async with self._slots:
                if not self._may_start(unreserved, ahead, collecting=collecting):
                    return None
                self._reserved += unreserved
                sent = loop.time()
                try:
                    answer = await self._watched(attempt(), timeout)
                except ExtractFailedError:
                    self._charge(cost)      # answered with no page: not refused
                    return None
                except ProviderError as error:
                    if error.status_code is not None:
                        self._refused = True
                        waits = (RATE_LIMIT_WAITS if error.status_code == 429
                                 else SERVER_ERROR_WAITS if error.retryable else ())
                        if refusals >= len(waits):
                            return None
                        wait = waits[refusals]
                        asked = min(error.retry_after or 0, MAX_RETRY_AFTER)
                        refusals += 1
                    else:
                        self._charge(cost)  # timed out, or the connection failed
                        if not retry_unanswered:
                            return None
                        retry_unanswered, wait, asked = False, 0, 0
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
                    self._reserved -= unreserved
                    if not collecting:      # collecting is several requests, not one
                        self._slowest = max(self._slowest, loop.time() - sent)
            if self._refused and self._bound_applies() and self._slowest >= SLOW_PACE:
                self._behind.set()
                wait = min(wait, QUICK_WAIT)
            wait = max(wait, asked)
            ahead = COLLECT_REQUESTS if collecting else requests
            if not self._may_start(unreserved, ahead, delay=wait, collecting=collecting):
                return None                 # no use waiting for an attempt that cannot start
            await self._pause(wait)

    def _may_start(self, units, requests, *, delay=0.0, collecting=False):
        """Whether an attempt may start `delay` seconds from now."""
        age = asyncio.get_running_loop().time() - self._started + delay
        return (not self._cancelled()
                and (collecting or age < START_CUTOFF)
                and not (requests and self._overruns_prompt_bound(age, requests))
                and self.spent + self._reserved + units <= BUDGET)

    def _overruns_prompt_bound(self, age, requests):
        return (self._refused and self._bound_applies()
                and age + requests * min(self._slowest, ONE_SECOND) > PROMPT_END)

    def _bound_applies(self):
        return not self._live and self._slowest <= PROMPT_ANSWER

    async def _pause(self, seconds):
        """Sleep, waking early on cancellation."""
        loop = asyncio.get_running_loop()
        until = loop.time() + seconds
        while not self._cancelled() and (left := until - loop.time()) > 0:
            await asyncio.sleep(min(left, CANCEL_POLL))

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
