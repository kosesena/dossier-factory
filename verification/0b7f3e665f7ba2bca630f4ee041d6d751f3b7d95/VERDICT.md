# BLOCK — S1-R2

**Exact candidate:** `0b7f3e665f7ba2bca630f4ee041d6d751f3b7d95`.
**Date:** 2026-11-30. Clean detached clone: `run-4/verify/candidate-r2`.
Product files were unchanged. One confirmed remaining failure; earlier F1, F2 and F3 reproductions now pass.

## R2-F1 — Repeated slow refusals still lose supported evidence

**Clauses:** §4 evidence/support and §8 ready-field completeness. Lead explicitly rejected trading completeness for the ten-second bound and included refusal-count three in this review.

Independent fixture frozen before execution: `evidence-lab.test`. Its only CEO evidence is `Evidence Lab CEO: Dana Ruiz.` in a targeted-search result and that URL's extract. Funding is supported only by the research claim `Evidence Lab raised $12M.`. Other fields are unknown. The normalized-domain search has no results. A local Nimble-shaped endpoint returns the first N attempts of each logical search/extract/research-start as 429, then succeeds; every answer waits 0.95 seconds. Research status/result polls succeed. No live requests, credentials or external access.

**Observed through the unchanged service and real WebRouter:**

| Refusals before success | Terminal time | CEO | Funding | Units | Maximum provider response time |
|---|---:|---|---:|---:|---:|
| 0, positive control | 6.4051 s | Dana Ruiz | 12000000 | 33 | 0.9553 s |
| 1, positive control | 7.2552 s | Dana Ruiz | 12000000 | 33 | 0.9548 s |
| 3 | **8.5152 s** | **unknown** | 12000000 | 32 | 0.9611 s |

The three-refusal build is `ready`, with 48 units left. Its successful targeted search already served the full supporting CEO sentence. It abandons extract retries before success and never asserts that served evidence. Expected: CEO `Dana Ruiz` with a supporting citation, funding 12000000, <=10 seconds and <=80 units. Timing and cost pass; completeness fails.

Independent simulated-router reproduction also fails: 9.2965 seconds, 32 units, CEO unknown. No-fault and one-refusal simulated controls retain both fields at 5.7117 and 6.8682 seconds respectively. Simulation is supporting evidence; the HTTP observation is the release finding.

Relevant code: `stage-1/app/research/providers.py:218` rejects a retry projected beyond the prompt limit; `:230` calculates that limit. `:128` retains only URLs from search results; `stage-1/app/research/build.py:113` adds page evidence only after extract returns. The prior parallel-stage fix does not eliminate this loss on the dependent search/extract path.

**Reproduction/evidence:** `controlled_provider.py`, `controlled_http.py`, `controlled-http-r2.json`; `completeness.py`, `completeness-r2.json`. Exact commands are in `commands.md`. Each build poll has a 30-second external bound. This was the declared three-refusal coverage case, not an added discretionary release gate.

## Fixed failures and bounded regression

- Original F1 real HTTP500 scenario now fails cleanly in **4.9222 seconds**, maximum provider response 0.9079 seconds, zero spend. `slow-http-r2.json`.
- All four F2 invalid-state cases now return 422 and leave the destination unchanged: invalid headcount enum, year1700, empty excerpt, 65-character ID. Valid export, mid-refresh restore and unchanged import clock pass. `supplement-r2.json`.
- Double-`www` unchanged-export positive control preserves stored domain `www.example.test`, ID, token and original idempotency response. `roundtrip-r2.json`.
- F3: 50 simultaneous distinct-domain builds under **2 vCPU / 3 GiB**, 12 sample companies plus 38 synthetic unknown domains. Maximum terminal time **4.2414 seconds** at delay0 and **8.2155 seconds** at delay0.9. Both complete50/50, retain69/69 supported fields, lose none; external aggregate3476 units equals dossier sum3476, max80/build. All POSTs202, maximum POST latency0.0647 seconds (delay0) /0.0216 seconds (delay0.9). `load50-summary-r2.json` includes per-domain times, values and independent price-count totals. Raw repeated mock page logs remain local in `run-4/verify/r2/load50-r2.json`; they are not the only evidence.
- Supplied isolated harness: **122 passed in33.76 seconds**. `harness-stage-1.log`, `harness-stage-1.counts.json`. Automatic later-stage overshoot probe ran; no later-stage specification or test log was read.
- Independent HTTP driver: **1145 checks, zero failures** across malformed/type/range boundaries, authentication, idempotency/concurrency, failed-refresh state, export/import/reset cancellation and the full sample corpus. `regression-r2.json`.
- Changed reservation guard: 100 competing one-unit calls plus a research call start/charge exactly80 units, reservation releases to0. A separate disposable process with only the before-call guard removed starts/charges125; the same check fails. `reservation-r2.json`, `reservation-fault-r2.json`. This is controlled simulation. The unchanged support-parser deliberate-fault demonstration from S1-R1 remains applicable.

## Independently reproduced efficiency comparison

Pinned baseline source: `ea05cecadd789f4ecf75979cc29e4849f62b4063`, clean detached worktree. Pinned experiment file from evidence commit `6eb221dd81b21f81cfc7b06ea0a1f530dfe0d53f`, SHA256 `30cdb3d8ca8732b5d66cec9dfe2e68beac72e5049d7ea5b7d1be0f317d4a5578`. Wrapper changes only runtime source/base-URL selection and replaces builder scoring with the independent oracle; A/B/C/D strategy functions are unchanged. Each build starts with a clean mock log, same12 companies at epoch0 in sorted order, no weather/faults. §9 pricing is independently recalculated; charged attempts and `on_spend` reconcile.

| Variant | External units | Independently correct / expected fields | Units per correct field | Sum of build times |
|---|---:|---:|---:|---:|
| A fast search baseline | 720 | 69/69 | 10.4348 | 1.9716 s |
| B all-query lite/extract | 555 | 69/69 | 8.0435 | 1.8739 s |
| C staged | 436 | 69/69 | 6.3188 | 2.2158 s |
| D no research | 211 | 61/69 | 3.4590 | 1.3799 s |

Metric is a **local proxy**, not an official benchmark. D loses eight correct fields, so its lower cost does not qualify. The eight false completeness rows in `baseline-score-r2.json` belong to deliberately rejected D, not candidate defects. Current R2's actual HTTP service also reproduces C's **436 units and69/69 fields**, max48/build. C preserves no-fault economy but cannot qualify for release while R2-F1 fails. `baseline_replay.py`, `baseline-score-r2.json`, `regression-r2.json` and pinned corpus hashes in `expected-epoch0.json` supply evidence. No new oracle change from the documented S1-R1 `static_text` correction.

## Changed-code maintainability inspection

The once-per-stage broad sweep is retained from S1-R1; this is the required inspection of subsequent changes.

- Structure: `research/build.py:118` names the three independent stages; `:133` uses TaskGroup to retain task ownership. Reservation and routing remain in Gateway. No structure blocker beyond R2-F1.
- Naming: `providers.py:103` documents held research units; `:111` names the stage overlap condition; `:237` clearly names cancellable waits. No naming issue.
- Duplication: model limits moved to `state.py:13`; `api/idempotency.py:25`, `fixtures.py:36` and snapshot validation share them. The original six-field tuple duplication remains a nonblocking drift note.
- Dead code: no confirmed unused branch in changed code. `_bound_applies` at `providers.py:234` is used both to trigger overlap and to limit attempts. Its policy still causes the requirement failure above.
- How to run: Docker/PORT commands remain valid; research README records the routing/overlap strategy. Tests are standard-library unittest in `stage-1/tests`; container entry point is unchanged.

## Limits, check outcome and stop condition

No live provider use was allowed. Long live 30/120/300-second timing was not empirically validated; no claim is made about production rate-limit behavior or timing. Load delay was configured at0.9 seconds; the mock does not log end-to-end client response durations, so only the measured build/request outcomes are asserted for that load test. Controlled refusal endpoint records actual response timings separately.

The non-fault sample comparison, F1/F2/F3, sole-evidence positive/negative controls, harness, reservation sensitivity and changed-code inspection are complete. Stop with one exact-SHA BLOCK verdict. Any fix needs a new integrated SHA; replay R2-F1 first, then targeted regression. No product code was edited, and the reviewed clone remains clean.

Offline submission check before evidence commit and at closure: only the four pending human artifacts `README.md`, `FACTORY.md`, `room.json`, `dossier-runway.com.json`; no evidence-created findings. The latter must be produced separately by the human, not by these local-mock checks.
