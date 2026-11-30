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
| `fixtures.py`, `snapshot.py` | Reset fixtures; export and import |
| `passwords.py`, `clock.py`, `domains.py` | scrypt hashing; service clock; domain rules |

- **Atomicity:** state is only touched on the event loop, with no `await` inside a
  read-modify-write. Handlers that await (body read, hashing) look the state up again after.
- **Reset and import** swap in a new `State`. A build started earlier sees `cancelled()`
  turn true, and whatever it still writes lands on the discarded objects.
- **Research** is reached only through `app.research.run_build(domain, on_spend=,
  cancelled=)`.

## Tests

`python -m unittest discover -s tests` checks which exported states import accepts.

## Input limits

Bodies: 1 MiB, or 64 MiB for reset and import (exports grow with the number of dossiers),
with at most two such control bodies in memory at once; above the limit is 413
`payload_too_large`. A body not received within 4 s (8 s for reset and import) is 400
`malformed_request`. A reset fixture holds at most 1000 users. Refresh bodies are not read.
Authenticated routes check the token before reading a body.
