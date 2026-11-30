# Research engine (`app/research`)

One build of a company's dossier: `await run_build(domain, on_spend=..., cancelled=...)`
returns `BuildOutcome(ok, fields)`. `domain` is already normalised. `fields` has the API's
shape. `on_spend(units)` is called for each charge as it is made.

| Module | Responsibility |
|---|---|
| `support.py` | Appendix A. The only place that decides whether an excerpt supports a value |
| `pages.py` | Header and prose of a served text, and candidate excerpts from pages and snippets |
| `providers.py` | `Gateway`: every call through `web_router`, §9 charging, the 80-unit guard, retries, time limits, cancellation |
| `build.py` | What to ask, which research claims to keep, and each field's value and citations |

Environment: `NIMBLE_API_KEY`, `NIMBLE_BASE_URL`. Only `nimble` is used; Tavily is not.
Dependency: `webrouter[search,extract,research]>=0.12.0`.

## What counts as evidence

Every text a provider serves for a URL, as soon as it arrives: each result's snippet from
every search (also for a URL seen before), each extracted page, and each research citation.
Nothing later has to confirm it or removes it. Two exclusions keep citations honest:

- From a snippet, only an edge sentence that shows a cut and that no line break follows: the
  last one when the snippet ends in an ellipsis or is exactly 300 characters (where `lite`
  cuts); the first words when the snippet begins with an ellipsis. A line break proves a
  sentence whole. An ellipsis anywhere else excludes nothing.
- A research citation, or any excerpt, that the extracted page has only in its header.

**For production:** a live provider that cut text elsewhere without a mark, or joined distant
fragments with an ellipsis in mid-text, could have a fragment cited that the full page words
differently. The mock does neither.

## What bounds a build

- **Spend:** each attempt reserves its cost before it starts, and starts only if spend plus
  reservations stays at or under 80. SDK retries are off, so no attempt goes uncounted.
- **Retries:** an attempt refused with an error status is free: up to three retries for 429,
  two for 5xx, none otherwise. An unanswered attempt costs full price. Only the domain
  search is retried after one, once.
- **Time:** no call starts after 180 s. Search and extract are waited on for 60 s, a
  research result for 90 s. The research result may be collected after the 180 s cutoff.
- **The 10 s bound:** two rules, while every answer has arrived within 1.25 s (1 s plus our
  own overhead). After a refusal at a pace of 0.3 s or more, the stages not yet started run at
  once and retries wait 0.05 s instead (the slow answers already space them out), so evidence
  is not lost to waiting: three 429s of 1 s each before every success still fit. And after
  any refusal, no request or retry starts that could not finish by 9.5 s at the slowest pace
  seen, taken as 1 s at most (a research run counts as three requests). One slower answer
  lifts both rules. Neither applies to the live providers (`NIMBLE_BASE_URL` unset, or host
  `sdk.nimbleway.com`).
- **Load:** attempts are spread over 16 routers, because one connection pool shared by many
  builds costs a whole core.
- **Cancellation:** checked before every attempt, and every 0.2 s while one is in flight or
  waiting to be retried.

## Why this strategy

Measured on the 12 sample companies against the mock, epoch 0, with spend taken from the
mock's call log. "Correct" counts fields given a value the corpus evidence supports.

| Strategy | Units | Mean per build | Correct fields | Fields lost |
|---|---|---|---|---|
| `fast` searches (5 units), all up front, research always | 720 | 60.0 | 69 | 0 |
| `lite` and extract, all searches up front, research always | 555 | 46.2 | 69 | 0 |
| **Staged: `lite` and extract, stop when every field is known** | **436** | **36.3** | **69** | **0** |
| Staged without research (rejected) | 211 | 17.6 | 61 | 8 |

The early stop is safe because a field only has to be `known` when some evidence supports a
value: once all six are, further calls cannot change any status.
