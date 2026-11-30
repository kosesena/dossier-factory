# Organisation

One Python process (Starlette on uvicorn). Run it as described in `RUN.md`; without
Docker: `pip install -r requirements.txt && PORT=8080 python -m app`.

## HTTP service (`app/`, outside `app/research/`)

| Module | Responsibility |
|---|---|
| `__main__.py`, `application.py` | Server start; routes and error handlers |
| `api/` | Endpoints: `auth`, `dossiers`, `control`; shared `session` (bearer) and `idempotency` |
| `requests.py`, `errors.py` | Bounded input parsing; the error envelope |
| `state.py` | In-memory data model and the `Store` holding the current state |
| `builds.py` | Background builds, one per dossier |
| `fixtures.py` | Reset fixtures |
| `snapshot.py`, `imported_fields.py`, `checks.py` | Export and import, including the stage-1 upgrade |
| `passwords.py`, `clock.py`, `domains.py` | scrypt hashing; service clock; domain rules |

- **Atomicity:** state is only touched on the event loop, with no `await` inside a
  read-modify-write. Handlers that await (body read, hashing) look the state up again after.
- **Reset and import** swap in a new `State`. A build started earlier sees `cancelled()`
  turn true, and whatever it still writes lands on the discarded objects.
- **Research** is reached through `app.research.run_build(domain, on_spend=,
  cancelled=)`; the service stamps each candidate with the build's time as
  `retrieved_at`. Import uses the same `app.research.selection.select` as a build.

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

## Upgrade from stage 1

A stage-1 export holds only the citations of each field's value. Each cited page becomes
one candidate with no kind or publication time (so it ranks as an aggregator), retrieved
at the dossier's `researched_at`. Values that stage 1 did not export cannot be recovered;
the next build replaces the imported candidates.

## Tests

`python -m unittest discover -s tests` checks which exported states import accepts and how
a stage-1 export is upgraded.

## Input limits

Bodies: 1 MiB, or 64 MiB for reset and import (exports grow with the number of dossiers),
with at most two such control bodies in memory at once; above the limit is 413
`payload_too_large`. A body not received within 4 s (8 s for reset and import) is 400
`malformed_request`. A reset fixture holds at most 1000 users. Refresh bodies are not read.
Authenticated routes check the token before reading a body.
