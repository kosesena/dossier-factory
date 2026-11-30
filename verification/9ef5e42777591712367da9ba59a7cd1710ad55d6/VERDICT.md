# BLOCK — Stage 1 review S1-R1

Candidate: **9ef5e42777591712367da9ba59a7cd1710ad55d6**. This verdict applies only to that SHA. Reviewed from a clean detached clone at `run-4/verify/candidate-r1`; product files remained unchanged. Review date: 2026-11-30. Two confirmed failures are consolidated below.

## F1 — Fast error responses exceed the build deadline

Clause: §8 requires a build to end within 10 seconds when each provider call answers within one second. G2 also requires all-provider-error builds to fail within 10 seconds.

Conditions: exact candidate image, normal `python -m app` entry point, CPU 2, memory 3 GiB, local controlled provider endpoint, real installed WebRouter. Every request returns HTTP 500 after 0.9 seconds; no real provider or credential used.

Expected: terminal `failed` within 10 seconds, zero spend. Actual: **11.122795 seconds**, 24 error responses, maximum endpoint response duration **0.905373 seconds**, state `failed`, zero spend. Independent simulated-router reproduction: **11.323793 seconds** with every error arriving after 0.95 seconds.

Cause: `stage-1/app/research/providers.py:33` and `:34` define retry waits; `:123` retries calls; `stage-1/app/research/build.py:115` executes the initial search, field searches and research as three sequential phases. Three attempts and accumulated waits per phase exceed the fast-provider bound.

Evidence: `slow-http-r1.json`, `slow-errors-r1-b.json`; reproducible drivers `fault_server.py`, `slow_http.py`, `engine_review.py`. Commands in `commands.md`. This is an observed HTTP product failure, independently supported by simulation.

## F2 — Import accepts invalid model state and replaces the destination

Clauses: §10 invalid state must return 422 `validation_failed` without changing the destination; §3.5 IDs at most 64 characters; §4 allowed headcount ranges and 1..500-character excerpts; Appendix A.4 founded years 1800..2099.

Starting from the service's valid export, change exactly one value per case. The unchanged export is accepted as a positive control. Each of these mutations incorrectly returns **204**, and subsequent GET shows changed state:

| Mutation | Expected | Actual |
|---|---|---|
| `headcount_range.value = "invalid-range"` | 422, unchanged | 204, replaced |
| `founded_year.value = 1700` | 422, unchanged | 204, replaced |
| first legal-name citation excerpt empty | 422, unchanged | 204, replaced |
| dossier ID length 65 | 422, unchanged | 204, replaced |

Cause: `stage-1/app/snapshot.py:71` validates field shape and types without complete model constraints; `:103` accepts an unrestricted string as dossier ID. Evidence: `supplement.py` and `supplement-r1.json`. Exports and credentials were kept only in driver memory; no full private state is committed.

## Verified outcomes

- Supplied isolated harness: **122 passed**, stage 1, 37.22 seconds. See `harness-stage-1.log` and `harness-stage-1.counts.json`. Harness automatically ran an overshoot probe afterward; no later-stage spec or log was opened.
- Clean image build succeeded. Explicit PORT 8081 worked in a single service container. Internal Docker network restricted runtime access to local test endpoints. Image: `sha256:8cbf11d8c2479f19995cdcb2acb0e31911a9fe85a33e7fbeae06f11031bbb49e`.
- API error/type/domain/pagination/key boundaries, signup/login, auth precedence, idempotency scopes/replays, failed-key reuse and refresh semantics passed independent checks.
- Twenty simultaneous creates with one key, and twenty with distinct keys, each produced one dossier and one build. Fifty mixed requests all returned 200; maximum observed latency **0.282386 seconds**. Reads/list/login produced no provider calls.
- Reset/import cancellation left replacement state intact after three seconds. First-build export restored `failed`/unknown; mid-refresh export restored the previous completed dossier. Import preserved tokens, hashed-password login, original idempotency responses, IDs, fields, spend, timestamps; repeated import replaced destination state. Clock remained unchanged.
- Independent simulated gateway probes passed concurrency/reservation budget checks, 79/80/81 boundaries, 25-unit boundary checks, zero-cost HTTP refusal, charged connection failure and cancellation. Candidate passed support fixtures. `engine-r1-b.json`: 49 passing checks.
- Sensitivity demonstrated separately in disposable processes: removing only budget guard causes 81 starts/81 units (expected 80); removing only negation exclusion asserts $12M in a reportedly claim (expected unknown). `budget-mutation-r1.json`, `support-mutation-r1.json`. Candidate source and container service remain intact. These are simulated behavior faults, not candidate findings.

## Independent efficiency measurement

Frozen workload: 12 sample companies, epoch zero, sorted domain order, fresh fixture/mock accounting for each build; input file hashes in `expected-epoch0.json`. Cost from external mock logs, independently recalculated with §9 prices, compared with dossier `spent_units`. Failed/retried calls are included; this particular no-fault workload had no charged failures.

Chosen strategy C: **69/69 independently correct supported fields**, **436 units**, maximum **48 units/build**; **6.31884 units per correct field**, a **local proxy**. Sum of measured POST-to-terminal build times: **2.361981 seconds**. All emitted citations passed support and served-prose provenance checks. Per-company rows and actual mock served text are retained in `results-r1-docker-c.json`; corrected score in `rescore-r1.json`.

Oracle correction: the initial expected set read each page's `text`; the mock's `Page.from_entry` serves `static_text` when present. This caused three false mismatches, although all citations passed independent support and provenance. Corrected the oracle using mock infrastructure behavior and rescored the same captured outcomes without rerunning provider calls. Preserved `expected-epoch0-original.json`, the corrected file and the original failed rows. Workload hashes and pricing did not change. Supported-field count remains 69.

Core reports baseline A = 720 units/69 fields and rejected D = 211/61. These variant measurements have **not** yet been independently reproduced from immutable experiment artifacts. C's measured economy does not qualify it for release while mandatory F1/F2 fail.

## Finite maintainability sweep (once for this stage)

| Item | Observation |
|---|---|
| Structure | Clear engine/HTTP boundary: `app/research/build.py:96`, `app/builds.py:27`; source responsibilities documented in `NOTES.md:8`. |
| Naming | `Gateway`, `Evidence`, `BuildRunner` and `spent_before_build` are explicit: `providers.py:72`, `build.py:39`, `builds.py:12`, `state.py:42`. No naming blocker. |
| Duplication | Six-field schema names duplicated at `state.py:12` and `research/support.py:6`; low-risk drift note, not a release blocker. |
| Dead code | Reviewed all S1 source modules; no confirmed dead-code finding. `api/dossiers.py:83` explains the broad path route. |
| How to run | Docker command and local-mock environment documented in `RUN.md:5` and `:19`; entry point honors PORT at `app/__main__.py:11`. |

F1/F2 are requirement failures, not maintainability preferences. No screens exist in S1.

## Coverage limits and stop condition

Review stops with the two consolidated failures. Live provider behavior remains unmeasured by explicit run-note prohibition; full 30/120/300-second live timing simulation, aggregate long-running many-domain builds, cross-process import port migration and immutable baseline experiment replay remain pending. The reservation/connection-failure checks are controlled in-process simulations, distinguished from actual HTTP observations. Broad maintainability review need not repeat on a fix; changed code still requires targeted inspection. Replay F1/F2 first on a new candidate SHA, then regression before any PASS.

Driver corrections: an early 413 can close the socket while urllib is sending; a concurrent send/read probe correctly captured 413. The first cancellation driver reused a token created after the saved export; corrected it to restore the saved token. The first simulated ProviderError fixture passed unsupported constructor arguments; corrected the fixture to populate actual exception attributes. Initial outputs remain local but are excluded from product-failure counts; relevant intermediate HTTP/oracle rows are preserved and explained above.

Offline submission check: only expected human artifacts absent: `README.md`, `FACTORY.md`, `dossier-runway.com.json`, `room.json`. No evidence-created findings. No product code edited. All work remained under run-4 and the permitted kickoff documentation/infrastructure.
