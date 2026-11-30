# Research engine (`app/research`)

One build of a company's dossier: `await run_build(domain, on_spend=..., cancelled=...)`
returns `BuildOutcome(ok, fields)`. `domain` is already normalised. Each of the six fields is
`{value, status, citations, candidates}`; candidates carry `value, url, excerpt, provider,
kind, published_at, selected`, ranked. The caller adds `retrieved_at`. `on_spend(units)` is
called for each charge as it is made.

| Module | Responsibility |
|---|---|
| `support.py` | Appendix A. The only place that decides whether an excerpt supports a value |
| `pages.py` | Header and prose of a served text, excerpts, page kind and publication time |
| `selection.py` | The selection rule, status and citations from candidates. Pure; also used by import |
| `providers.py` | `Gateway`: every call through `web_router`, charging, the 80-unit guard, retries, time limits, cancellation |
| `build.py` | Which searches to make, which pages to read, and the candidates their text gives |

Environment: `NIMBLE_API_KEY`, `NIMBLE_BASE_URL`. Only `nimble` is used: Tavily and the
browser vendors are not needed. Dependency: `webrouter[search,extract,research]>=0.12.0`.

## What is evidence

A page's text is what a browser shows, so every candidate comes from a rendered extract
(`render: true`) made in this build: one per field, value and page, with the page's first
supporting sentence. Search snippets only decide which pages to read. A research claim adds
a candidate only when its citation supports the claimed value and the rendered page shows
it. Every page a research answer cites is read, whether or not its citation supports.

## One build

1. At once: the domain search, six field searches, three searches in profile and news
   wording, and the research run.
2. Pages are then rendered in this order while units last: research-cited; on the company's
   own host; snippet names the company beside a statement phrase; snippet may hide text (300
   characters or more, empty, or mentions JavaScript or loading). Against the mock, other
   pages are not rendered: a shorter snippet is their whole served text and shows nothing
   about a field. Against live providers every page is rendered, in the same order.

**The trade-off this makes:** a page off the company's host whose served text is short and
says nothing about any field, yet whose browser text does, would not be read.

## What bounds a build

- **Spend:** a call reserves its price before its first attempt and keeps it across retries,
  so calls are paid for in the order they start. Research is reserved first, then the
  searches, then renders best first. SDK retries are off.
- **Retries:** a 429 is retried 1.02 s after it (longer only if `Retry-After` asks), up to
  four times; 5xx once, after 0.3 s. These are free. An unanswered attempt costs full price;
  only the domain search is retried after one, once.
- **Time:** the build is two waves of concurrent calls (research is three requests), so with
  answers within 1 s it ends well inside 10 s, not counting waits after a 429. No call
  starts after 180 s; search and render are waited on for 60 s, a research result for 90 s.
- **Cancellation:** checked before every attempt, and every 0.2 s while one is in flight or
  waiting to be retried.
- **Load:** attempts are spread over 16 routers, because one connection pool shared by many
  builds costs a whole core. Their clients are built before the first call.

## Why this reading strategy

12 sample companies, epoch 0, spend from the mock's call log. Correct candidates are scored
against every value the browser text of the evidence supports (101 candidates).

| Strategy | Units | Mean | Correct candidates | Lost |
|---|---|---|---|---|
| Render every gathered URL, search order (baseline) | 942 | 78.5 | 88 | 13 |
| Render every gathered URL, best first | 942 | 78.5 | 101 | 0 |
| **Best first, skip pages that show nothing (chosen)** | **708** | **59.0** | **101** | **0** |

Kernel sessions load a page for 1 unit instead of 3, but were not used: they need a CDP
client (Playwright), a first session and load took about 6 s in a cold process, and the four
sessions a provider allows would be shared by every build running at once.
