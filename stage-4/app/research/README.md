# Research engine (`app/research`)

One build of a company's dossier: `await run_build(domain, on_spend=..., cancelled=...)`
returns `BuildOutcome(ok, fields, versions)`. `domain` is already normalised. Each of the
seven fields is `{value, status, citations, candidates, true_from}`; candidates carry
`value, url, excerpt, provider, kind, published_at, true_from, selected`, ranked, and an
executive's also `title`. `versions` holds one `{url, true_from, candidates}` for each page
whose browser text the build got, with or without candidates; each candidate names its
`field`. The caller adds `retrieved_at` and `learned_at`. `on_spend(units)` is called with a
call's price before the call is sent, and with its negative if the call is refused with an
error status or never sent; the sum is the build's spending, and never less than what the
provider has charged.

| Module | Responsibility |
|---|---|
| `support.py` | Appendix A, with the three executive titles. The only place that decides whether an excerpt supports a value |
| `pages.py` | Header and prose of a served text, excerpts, page kind, publication time and `true_from` |
| `selection.py` | The selection rule, status and citations from candidates, and the per-title rule for `executives`. Pure; also used by import |
| `versions.py` | Which page versions hold on a date, and each field's value from them (`values_at`). Pure |
| `changes.py` | Whether a build adds an `initial`, `change` or `correction` entry for a field. Pure |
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
   wording, and the research run (which asks for the six fields only).
2. Pages are then rendered in this order while units last: research-cited; on the company's
   own host; snippet names the company beside a statement phrase; snippet may hide text (300
   characters or more, empty, or mentions JavaScript or loading); then all other pages. No
   page is left out by choice, since a browser may show what no snippet does. The order only
   decides which pages the units reach: 15 or 16 renders, fewer than a large company has
   pages.

## What bounds a build

- **Spend:** a call reserves its price before its first attempt and keeps it across retries,
  so calls are paid for in the order they start. Research is reserved first, then the
  searches, then renders best first. Each attempt counts as spent from before it is sent,
  since a call still unanswered when the process dies costs its price; a refusal gives the
  units back. SDK retries are off.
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

## Why this search set

12 sample companies, epochs 0 and 1, spend from the mock's call log. Correct candidates are
scored against every value, executives included, that the browser text of the evidence
supports (129 at epoch 0, 132 at epoch 1).

| Searches | Units (each epoch) | Correct, epoch 0 | Correct, epoch 1 |
|---|---|---|---|
| Stage 2's ten and three for the executive titles (baseline) | 951 | 129 | 131 |
| **Stage 2's ten (chosen)** | **942** | **129** | **131** |

Both miss the same epoch-1 candidate: no search returns its page. Pages are rendered best
first while the 80 units last (see above): skipping pages that show nothing would cost less
and lost nothing in stage 2, but could miss a value only a browser shows. The three searches
in profile and news wording were chosen against the sample corpus, so their reach on other
corpora is not shown.

Kernel sessions load a page for 1 unit instead of 3, but are not used: they need a CDP
client (Playwright), a first session and load took about 6 s in a cold process, and the four
sessions a provider allows would be shared by every build running at once.
