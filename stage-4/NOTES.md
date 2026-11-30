# Organisation

One Python process (Starlette on uvicorn). Run it as described in `RUN.md`; without
Docker: `pip install -r requirements.txt && PORT=8080 python -m app`.

## HTTP service (`app/`, outside `app/research/`)

| Module | Responsibility |
|---|---|
| `__main__.py`, `application.py` | Server start; routes and error handlers |
| `api/` | Endpoints: `auth`, `dossiers`, `batches`, `changes`, `control`; shared `session` (bearer) and `idempotency` |
| `requests.py`, `errors.py` | Bounded input parsing; the error envelope |
| `state.py` | In-memory data model |
| `storage.py` | The `Store` holding the current state and its copy on disk |
| `history.py` | What a ready build adds: fields, `learned_at`, history and feed; `as_of` and versions |
| `builds.py` | Background builds, one per dossier; reserves a batch's budget |
| `origins.py` | Which origins an import accepts: those research can record (`lineage.is_emittable`), or an upgrade's fallback for a page with no usable host. A build stores research's origin unchanged |
| `standing.py` | `corroborated_since`, from the standing origins of each value or member |
| `fixtures.py` | Reset fixtures |
| `snapshot.py`, `imported_fields.py`, `checks.py` | Export and import of this stage's state |
| `upgrade.py` | Dossiers from exports of stages 1 to 3 |
| `passwords.py`, `clock.py`, `domains.py` | scrypt hashing; service clock; domain rules |

- **Atomicity:** state is only touched on the event loop, with no `await` inside a
  read-modify-write. Handlers that await (body read, hashing) look the state up again after.
- **Reset and import** swap in a new `State`. A build started earlier sees `cancelled()`
  turn true, and whatever it still writes lands on the discarded objects.
- **Research** is reached through `app.research`: `run_build` returns the page versions
  a build gathered. The service stamps their candidates with `retrieved_at` and
  `learned_at` and makes the fields with the same selection rule that import checks.
  `changes.entry_type` types history entries; `versions.values_at` answers `/values`.

## History and durability

Each build is kept: its time, outcome, spending and, when ready, its fields and page
versions. `as_of` returns the stored fields of one build; `/values` replays the versions.
A ready build's record, history entries and feed entries are added together.

State is written to SQLite in `$DATA_DIR` (WAL, full sync) in one transaction before the
request that changed it is answered, or before a finished build is visible to anyone. A
build's own row is written when it starts. The engine asks to spend before sending each
call (`on_spend`), and the reservation is written to the build's row, which names its
batch, before the call may leave; a refused call is released. A killed process restarts with all of
that. Every build that was running is then ended at once as `failed`: the fields stay as
they were, and everything reserved or billed stays in `spent_units`, also in the batch's.
It is not resumed, so a build never spends more than 80 units across a restart. The rows
are export records, checked on load like an import.

## Batches

A batch records which domains' first builds it ran; its spending is theirs, which import
requires exactly. A batch's builds reserve from one budget. The first call that would take the batch past
`budget_units` is refused before it is sent and closes the batch: none of its builds
makes another provider call, even a cheaper one or after a release, and each completes
with what it has. (A build's own 80-unit limit affects that build only.) The engine is
also told to plan each build around an even share of the budget (at most 80), so that the
research runs of a large batch do not take what is needed to read pages. All of a
batch's builds start at once, so shares are set once: what a build leaves unused of its
share is not given to the others.
All reservations happen on the event loop, so concurrent builds cannot overrun it. A
domain that already has a dossier is listed but not researched.

## Screens (`app/web/`)

One HTML shell (`api/pages.py`) and plain ES modules; nothing is built or fetched from
elsewhere, and a content security policy allows only this service's files. Provider text
is only ever inserted as text. `GET /dossiers/{domain}` returns the shell for
`Accept: text/html` and JSON otherwise.

| File (`static/js/`) | Responsibility |
|---|---|
| `main.js` | Navigation and which screen a URL shows |
| `screens/` | `auth`, `list`, `dossier`, `evidence`, `contested` |
| `api.js` | Session (kept in `localStorage`) and calls, classed ok / refused / unknown |
| `writes.js` | Retry of a research or refresh with the same key while its outcome is unknown |
| `reads.js` | Latest read wins |
| `dom.js`, `format.js`, `identity.js`, `icons.js` | Elements, wording, monograms, field icons |

The grid has two columns from 600 to 1023 px and one below. To check every screen's
columns in a browser, run `tests/layout_check.py` (see its header).

The contested screen reads the list and then each researched dossier, eight at a time.

Import trusts nothing derived: from each build's time and page versions it makes the
fields, `learned_at`s, history and feed again with the code a build uses, and requires
the stored ones to be exactly those. A candidate's `learned_at` is therefore the time of
the first build, in build order, that gathered it.

## Upgrades

Imported candidates take the host of their URL as origin; no earlier stage gathered
investors. A stage-3 export keeps its builds: each is made again from its page versions
by this stage's rules, and what stage 3 had stored must come out the same.

Stage-1 and stage-2 exports record no earlier builds, so a researched dossier arrives as
one ready build at `researched_at` holding all its spending, with one page version per
candidate URL and one `initial` history entry per field that has a value. `true_from` is
the UTC date of `published_at`, else null (their exports record no `Effective` date).
A stage-1 export holds only citations: each cited page becomes one candidate with no kind
or publication time. Values an earlier export did not record cannot be recovered; the
next build replaces the imported candidates. Executives start unknown.

## Tests

`python -m unittest discover -s tests` checks history, the feed, `as_of`, `/values`,
durability, that no replaced part of an export can crash an import, which exported states import accepts and how earlier exports are upgraded.

## Input limits

Bodies: 1 MiB, or 64 MiB for reset and import (exports grow with the number of dossiers),
with at most two such control bodies in memory at once; above the limit is 413
`payload_too_large`. A body not received within 4 s (8 s for reset and import) is 400
`malformed_request`. A reset fixture holds at most 1000 users. Refresh bodies are not read.
Authenticated routes check the token before reading a body.
