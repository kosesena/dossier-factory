# Research engine (`app/research`)

One build of a company's dossier:
`await run_build(domain, on_spend=..., cancelled=..., may_spend=..., budget=80)` returns
`BuildOutcome(ok, fields, versions)`. `domain` is already normalised. Each of the eight
fields is `{value, status, citations, candidates, true_from, origins, corroborated}`;
candidates carry `value, url, excerpt, provider, origin, kind, published_at, true_from,
selected`, ranked, and an executive's also `title`. `versions` holds one `{url, true_from,
candidates}` for each page whose browser text the build got, with or without candidates; each
candidate names its `field`. The caller adds `retrieved_at`, `learned_at` and
`corroborated_since` (`selection.member_origins` gives each member's origins among any
candidates).

- `on_spend(units)` is called with a call's price before the call is sent, and with its
  negative if the call is refused with an error status or never sent; the sum is the build's
  spending, and never less than what the provider has charged.
- `may_spend(units)` is asked right before each attempt, with 0 for a free one (collecting a
  research run). `True` for a paid one is followed, with no `await` between, by
  `on_spend(units)`. The first `False` ends the build's calls: that one and every later one,
  free or cheaper, is not made, and the build completes with what it has. Calls already
  sent are still waited for.
- `budget` is the most this build may spend (never over 80). A batch passes each build its
  share, so that the build can plan (below).
- `ok` is false on cancellation, and when no call succeeded and either one that was sent
  failed or none could be sent for any reason but a budget. So a build that a budget stopped
  before any call failed is `ok`, with every field unknown if it got nothing.

| Module | Responsibility |
|---|---|
| `support.py` | Appendix A, with the three executive titles. The only place that decides whether an excerpt supports a value |
| `pages.py` | Header and prose of a served text, excerpts, publication time and `true_from` |
| `lineage.py` | Registrant, lookalikes, the kind a page counts as, and its origin |
| `selection.py` | The selection rule, status and citations from candidates, the rules for `executives` and `investors`, origins and corroboration. Pure; also used by import |
| `versions.py` | Which page versions hold on a date, and each field's value from them (`values_at`). Pure |
| `changes.py` | Whether a build adds an `initial`, `change` or `correction` entry for a field. Pure |
| `providers.py` | `Gateway`: every call through `web_router`, charging, the budget guards, retries, time limits, cancellation |
| `build.py` | Which searches to make, which pages to read, and the candidates their text gives |

Environment: `NIMBLE_API_KEY`, `NIMBLE_BASE_URL`. Only `nimble` is used: Tavily and the
browser vendors are not needed. Dependency: `webrouter[search,extract,research]>=0.12.0`.

## What is evidence

A page's text is what a browser shows, so every candidate comes from a rendered extract
(`render: true`) made in this build: one per field, value and page, with the page's first
supporting sentence. Search snippets only decide which pages to read. A research claim adds
a candidate only when its citation supports the claimed value and the rendered page shows
it. Every page a research answer cites is read, whether or not its citation supports.
A research claim is never a candidate of `investors`.
A URL that is not `http` or `https`, or has no usable host (it cannot be parsed, only dots
are left, it holds whitespace, or has a `:` outside an IPv6 address without a zone), is never
read; a
`Canonical` line naming such a URL is ignored. An origin taken from a URL is
`lineage.url_host`'s: lower case, no trailing dot, otherwise as the URL writes it (a
backslash stays). Callers store origins unchanged. `lineage.is_emittable(origin)` is the one
test of whether a build can have recorded an origin; whoever validates stored origins uses
it and keeps no character rules of its own.

## One build

1. At once: the domain search, six field searches, three searches in profile and news
   wording, and the research run (which asks for the six fields only).
2. Pages are then rendered in this order while units last: research-cited; on the company's
   own host; snippet names the company beside a statement phrase; snippet may hide text (300
   characters or more, empty, or mentions JavaScript or loading); then all other pages. No
   page is left out by choice, since a browser may show what no snippet does. The order only
   decides which pages the units reach: at most 15 or 16 renders, fewer than a large company
   has pages. Pages that show nothing leave 3 units unspent for the next step.
3. Each read page gets its origin. An original named by `Canonical` that was not itself read
   is fetched by a plain extract (1 unit; only its header lines matter), at most three in a
   row. One that no call can serve or pay for counts as the host of its URL. An original
   fetched only for this is not evidence: it gives no candidate and no version.

## A build with a share of a batch's budget

Under 60 units a build makes no research run: its 25 units would leave too little to read
pages with, and a claim counts only on a page read. It also makes one search per four units
(the domain's first, at most ten). From 60 units it works as above.

## What bounds a build

- **Spend:** a call reserves its price before its first attempt and keeps it across retries,
  so calls are paid for in the order they start. Research is reserved first, then the
  searches, then renders best first. Each attempt counts as spent from before it is sent,
  since a call still unanswered when the process dies costs its price; a refusal gives the
  units back. SDK retries are off.
- **Retries:** a 429 is retried 1.02 s after it (longer only if `Retry-After` asks), up to
  four times; 5xx once, after 0.3 s. These are free. An unanswered attempt costs full price;
  only the domain search is retried after one, once.
- **Providers failing:** a refused call is free and the build goes on with what the others
  give: without research, from searches and pages. It fails only as `ok` says above.
- **Time:** the build is two waves of concurrent calls (research is three requests) and up
  to three more for originals, so with answers within 1 s it ends inside 10 s, not counting
  waits after a 429. No call
  starts after 180 s; search and render are waited on for 60 s, a research result for 90 s.
- **Cancellation:** checked before every attempt, and every 0.2 s while one is in flight or
  waiting to be retried.
- **Load:** attempts are spread over 16 routers, because one connection pool shared by many
  builds costs a whole core. Their clients are built before the first call.

## Why this reading strategy

All 12 sample companies, epochs 0 and 1 (24 builds of 80 units), spend from the mock's call
log. Correct fields are scored on the six companies that have stage-4 expected values.

| Variant | Units, 24 builds | Correct, of 96 | Units per correct field | Candidates |
|---|---|---|---|---|
| **Render every gathered page, best first, while units last (chosen)** | **1832** | **96** | **9.44** | **308** |
| Skip pages whose whole snippet shows nothing | 1490 | 96 | 7.09 | 308 |
| Chosen, without the three wording searches | 1796 | 96 | 9.06 | 301 |

Skipping pages is 19% cheaper and changed nothing on the sample, but it is not a sound rule:
`ferncliff-foods.test/team` is served as 208 characters with no sign of hidden text, and only
the browser shows its chief executive. It is read because it is on the company's own host;
the same page elsewhere would be skipped with units left to read it. Without the wording
searches, seven candidates are lost and two fields stop being corroborated.

A batch's budget is where the build plans for fewer units. Six keyed companies at once, one
shared budget that stops all calls at the first it cannot pay (epoch 0, 48 fields, of which
47 have a value to find):

| Batch budget | 120 | 180 | 240 | 300 | 360 | 480 |
|---|---|---|---|---|---|---|
| Every build given 80: correct fields | 0 | 0 | 8 | 20 | 31 | 47 |
| **Each given its share: correct fields** | **37** | **43** | **43** | **43** | **47** | **47** |
| Units spent with shares | 117 | 153 | 225 | 276 | 339 | 453 |

With 80 each, the research runs of builds started together take the budget before any page
is read. The thresholds (research from 60, one search per four units) and the wording
searches were chosen against the sample corpus, so their reach on other corpora is not
shown. At a budget of 120 one field's value differed from the expected one (older evidence
only).

Kernel sessions load a page for 1 unit instead of 3, but are not used: they need a CDP
client (Playwright), a first session and load took about 6 s in a cold process, and the four
sessions a provider allows would be shared by every build running at once.
