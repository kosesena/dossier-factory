"""Every provider call of a build, made through web_router and charged by the cost table.

A `Gateway` belongs to one build. A call reserves its price before its first attempt and
keeps it until it resolves, so calls started in order of priority are paid for in that
order. Each attempt is reported to `on_spend` as spent before it is sent, because one that
is never answered (the process may be killed while it waits) costs its price. A negative
report takes it back when the attempt is refused with an error status, or never sent. Each
attempt is bounded in time and the number of attempts is bounded, so every method returns.

Right before each attempt is sent, free ones included, `may_spend` is asked for its price (a
budget shared with other builds). Its first refusal ends the gateway's calls: the attempt is
not made, and neither is any later one.
"""

import asyncio
import contextlib
import itertools
import os
import weakref
from dataclasses import dataclass

# The SDK imports its resources on a client's first use of them: about 0.1 s that would
# fall inside a build's first calls.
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
RENDER_COST = 3          # an extract that loads the page in a browser, per URL requested
EXTRACT_COST = 1         # a plain extract, per URL requested
RESEARCH_COST = 25       # when the run is started; collecting it is free
MAX_RESULTS = 10

# Seconds. A call is waited on for at least 30 s, and a build ends within 300 s: no call
# starts after START_CUTOFF and none is waited on longer than RESEARCH_TIMEOUT.
CALL_TIMEOUT = 60.0
RESEARCH_TIMEOUT = 90.0
START_CUTOFF = 180.0
CANCEL_POLL = 0.2
# The same call made again less than 1 s after a 429 is refused again; waiting longer than
# needed would count against the build's 10 s. No call is refused this way more than three
# times in a row; one spare retry covers a call that another build is also making.
RATE_LIMIT_WAIT = 1.02
RATE_LIMIT_RETRIES = 4
SERVER_ERROR_WAIT = 0.3  # one retry: more would not fit 10 s with answers taking 1 s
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
    # The SDK's own retries are off: every attempt is paced and charged here.
    router = AsyncWebRouter(PROVIDER, provider_config={
        PROVIDER: {"max_retries": 0, "timeout": CALL_TIMEOUT}})
    # Clients are otherwise built inside a router's first calls.
    router.warmup()
    with contextlib.suppress(ConfigurationError):     # without a key, each call fails
        router.get_research_provider(PROVIDER)
    return router


class _Cancelled(Exception):
    """The build was cancelled while a call was in flight."""


@dataclass(frozen=True)
class Claim:
    """A research answer's claimed value for a field and one excerpt cited for it."""
    field: str
    value: object
    url: str
    excerpt: str


@dataclass(frozen=True)
class Research:
    """A research answer: its claims, and every page it cites for a field."""
    claims: tuple = ()
    cited: tuple = ()


class Gateway:
    """One build's provider calls and spending."""

    def __init__(self, on_spend, cancelled, may_spend=lambda _units: True, budget=BUDGET):
        self._budget = min(budget, BUDGET)
        self._errored = False               # an attempt that was sent came to nothing
        self._closed = False                # `may_spend` has refused: no more calls
        self._on_spend = on_spend
        self._cancelled = cancelled
        self._may_spend = may_spend
        self._slots = asyncio.Semaphore(CONCURRENT_CALLS)
        self._started = asyncio.get_running_loop().time()
        _loop_routers()                     # built before the first call, not inside it
        self._reserved = 0                  # held for calls, not yet reported as spent
        self.spent = 0                      # the sum of what `on_spend` has been told
        self.succeeded = False

    @property
    def failed(self):
        """Whether the build's calls came to nothing: none succeeded, and either one that was
        sent failed or something other than a budget kept them from being sent."""
        stopped_by_budget = self._closed or self._budget < SEARCH_COST
        return not self.succeeded and (self._errored or not stopped_by_budget)

    async def search(self, query, *, retry_unanswered=False):
        """The (URL, snippet) of each result of a lite search; none when it fails."""
        response = await self._paid_call(
            SEARCH_COST, retry_unanswered=retry_unanswered,
            attempt=lambda: _router().search(
                query, search_depth="lite", max_results=MAX_RESULTS, data_apis=False))
        if response is None:
            return []
        return [(result.url, result.content or "") for result in response.results if result.url]

    async def render(self, url, *, keep=0):
        """The text a browser shows for the page, or None. `keep` units stay unspent."""
        response = await self._paid_call(
            RENDER_COST, keep=keep,
            attempt=lambda: _router().extract(
                url, format="markdown", provider_options={"render": True}, data_apis=False))
        if response is None or not response.documents:
            return None
        return response.documents[0].content

    async def served_text(self, url):
        """The page's text as served, without a browser, or None when no page is served:
        enough for its header lines, at a third of a rendering's price."""
        response = await self._paid_call(
            EXTRACT_COST,
            attempt=lambda: _router().extract(url, format="markdown", data_apis=False))
        if response is None or not response.documents:
            return None
        return response.documents[0].content

    async def research(self, domain):
        """One research run asking for all six fields."""
        query = f"Research the company at the domain {domain} and report: {', '.join(FIELDS)}"
        job = await self._paid_call(
            RESEARCH_COST, counts_as_success=False,
            attempt=lambda: _router().submit_research(query, output_schema=RESEARCH_SCHEMA))
        if job is None:
            return Research()
        # Collecting costs nothing and may happen after the last time a call can start.
        response = await self._call(
            0, timeout=RESEARCH_TIMEOUT, may_start_late=True,
            attempt=lambda: job.aresult(timeout=RESEARCH_TIMEOUT))
        return Research() if response is None else _research(response)

    async def _paid_call(self, cost, *, keep=0, **options):
        """A call whose price is reserved until it resolves, if the budget has it."""
        if not self._affordable(cost + keep):
            return None
        self._reserved += cost
        return await self._call(cost, **options)

    def _affordable(self, units):
        return self.spent + self._reserved + units <= self._budget

    async def _call(self, cost, *, attempt, timeout=CALL_TIMEOUT, retry_unanswered=False,
                    counts_as_success=True, may_start_late=False):
        """The answer to a call, retried while that is allowed, or None. The caller has
        reserved `cost`, and the reservation ends here.

        An attempt refused with an error status is free. One that is never answered is
        charged in full, and retried once only on request and only if the budget has the
        price again.
        """
        rate_limited = 0
        server_errors = 0
        held = cost                         # what of `cost` is still only reserved
        try:
            while True:
                async with self._slots:
                    if not self._may_start(may_start_late):
                        return None
                    if not self._may_spend(cost):
                        self._closed = True
                        return None
                    self._spend(cost)       # before the request leaves
                    held = 0
                    try:
                        answer = await self._watched(attempt(), timeout)
                    except ExtractFailedError:
                        self._errored = True
                        return None         # answered with no page: not refused
                    except ProviderError as error:
                        self._errored = True
                        if error.status_code is not None:
                            self._spend(-cost)
                            held = cost
                        if error.status_code == 429 and rate_limited < RATE_LIMIT_RETRIES:
                            rate_limited += 1
                            wait = max(RATE_LIMIT_WAIT,
                                       min(error.retry_after or 0, MAX_RETRY_AFTER))
                        elif (error.status_code not in (None, 429) and error.retryable
                              and not server_errors):
                            server_errors, wait = 1, SERVER_ERROR_WAIT
                        elif error.status_code is not None:
                            return None
                        else:               # timed out, or the connection failed
                            if not (retry_unanswered and self._affordable(cost)):
                                return None
                            self._reserved += cost
                            held = cost
                            retry_unanswered, wait = False, 0
                    except _Cancelled:
                        return None
                    except TimeoutError:
                        self._errored = True
                        return None
                    except WebRouterError:
                        self._errored = True
                        # A request never sent (or, free anyway, a run not finished in time).
                        self._spend(-cost)
                        held = cost
                        return None
                    except Exception:  # noqa: BLE001  an answer the SDK could not read
                        self._errored = True
                        return None
                    else:
                        self.succeeded = self.succeeded or counts_as_success
                        return answer
                await self._pause(wait)
        finally:
            self._reserved -= held

    def _may_start(self, may_start_late):
        age = asyncio.get_running_loop().time() - self._started
        stopped = self._closed or self._cancelled()
        return not stopped and (may_start_late or age < START_CUTOFF)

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

    def _spend(self, units):
        """Report units as spent, from the reservation; negative units go back into it."""
        if units:
            self._reserved -= units
            self.spent += units
            self._on_spend(units)


def _research(response):
    values = response.structured if isinstance(response.structured, dict) else {}
    claims, cited = [], []
    for citation in response.citations:
        field = (citation.field or "").removeprefix("$.")
        if field in FIELDS and citation.url:
            cited.append(citation.url)
            if values.get(field) is not None:
                excerpts = citation.extra.get("excerpts") or [citation.snippet]
                claims += [Claim(field, values[field], citation.url, excerpt)
                           for excerpt in excerpts if isinstance(excerpt, str)]
    return Research(tuple(claims), tuple(dict.fromkeys(cited)))
