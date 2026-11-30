# S4-R3 independent evidence

Exact candidate b7b0aaeef157b338b7d6df322785da72dab35d55. VERDICT.md contains the BLOCK finding, results, reuse and limits. R3-PLAN.md was frozen before execution; plan.md carries S01–S19. Current execution is defined by result-inventory.json, commands-*.json, supplied-tests.json and harness reports. Other copied helper source is not a claim of current execution.

## Reproduction

All original paths are below `/Users/kosesena/Desktop/dossier-factory/band-work/run-4/`. Working directory: `verify/s4/r3`; exact detached clean clone: `verify/candidate-s4-r3`. To reproduce, restore this evidence into a fresh copy of that working location, archive prior outputs first, and clone/checkout the exact SHA. Drivers reset/import only their own disposable services. Never point them at production or another participant's services. Setup refuses resource-name collisions and does not remove existing resources.

From that working directory:

```sh
python3 repro_setup.py /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-s4-r3/stage-4
python3 import_origin.py
python3 import_batch.py
python3 origin_matrix.py
python3 hosts_setup.py
python3 host_review.py
python3 extra_setup.py
python3 holdback_setup.py
python3 run_regressions.py origins
python3 run_regressions.py batches
python3 run_regressions.py upgrades
python3 run_regressions.py sample
python3 run_regressions.py ui
```

Run groups serially; their mock/state fixtures are shared. Each subprocess has an explicit outside deadline and logs to its named `.txt`. commands-*.json records the exact executed command, duration and exit code. Timing-sensitive work ran after both harness modes completed. `hosts_setup.py` adds the HTTP host corpus; `extra_setup.py` adds the arrival barrier and earlier accepted services; `holdback_setup.py` adds the current-member corpus service. The fixture labelled holdback is used for the completed member/idle controls here, not a new completeness allegation.

Required local images: `dossier-web` from kickoff `challenges/dossier/web`; accepted source images `s1-verify-r6`, `s2-verify-r5`, `s3-verify-r3` from the exact accepted earlier candidates, as used/documented in R1. Only dummy local provider keys are used. Setup and resource-limits.json record the current 2CPU/3GiB containers. Private exports and tokens remain in process memory; evidence retains public fields, assertion outcomes and required provider measurements only.

Browser/strategy drivers use `/Users/kosesena/Desktop/dossier-factory/band-work/run-4/checks/core/venv/bin/python -B` solely as an installed Playwright/WebRouter dependency environment. Candidate imports always point to the clean clone. The independently scored A/B/C/D replay freezes workload/config/pricing and hashes in comparison-boundary.json. Full outputs and external paid calls are retained in efficiency.json.

## Pure controls and deliberate faults

Mount this evidence at `/review`, the clean candidate stage at `/candidate:ro`, use image`s4-verify-r3` with `--network none` and working directory`/review`:

```sh
python -B pure_rules.py /candidate --out /review/pure-rules.json
python -B malformed_rules.py /candidate /review/malformed-rules.json
python -B recording_control.py /candidate /review/recording-control.json
python -B ipv6_engine_control.py /candidate /review/ipv6-engine-control.json
```

`python3 fault_replay.py <absolute-clean-stage-4>` executes passing candidate controls first, then copies source into temporary directories and inserts exactly one URL-filter bypass or origin-substitution fault. It records failures and removes both copies. These use synthetic/fake-provider inputs and actual engine/SQLite/import code; they make no network timing or paid-consumption claim. Actual HTTP host/restart evidence is separate.

## Harness and supplied tests

From `/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026` with its `.venv/bin/python`:

```sh
python -m harness run --track dossier --repo /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-s4-r3 --stage 4 --mode isolated --out /Users/kosesena/Desktop/dossier-factory/band-work/run-4/checks/s4-verify-r3
python -m harness run --track dossier --repo /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-s4-r3 --all --mode isolated --out /Users/kosesena/Desktop/dossier-factory/band-work/run-4/checks/s4-verify-all-r3
```

Both completed serially. Next-stage probes in --all for earlier folders do not change their claimed stages. `harness/` stores completed reports; console output and compact summaries are included. Supplied40 tests ran in the exact image with the clean stage mounted read-only and network disabled; supplied-tests.json records the command/outcome.

## Evidence map

- F5: origin_matrix.py, origin-shape-expectations.json, origin-matrix.json/.txt and ipv6_engine_control.py/results. Lowercase IPv6 positive and actual engine spelling distinguish malformed normalization from allowed host syntax.
- Prior-fix replays: import-origin/import-batch and hosts/host-property outputs.
- Current relationships/limits: batch-model, batch-restart, batch-concurrency, load50, standing/members, upgrades/export-controls. All selected assertions are inventoried; the two F5 rows and four discovery-coverage rows are explicitly classified.
- Visual: current screens and upgrade-screens; VISUAL-REUSE.md states exactly what was inspected/reused. Changed-code inspection and carried Q1: CHANGED-CODE.md. Reviewer status correction: REVIEWER-NOTES.md.
- Prior evidence: R1 verification/c5f409a582b17aa3c9957c5e00a7b0e40a66a16a at f7fbbf941ba3c8563730575e8e7cf9d11b4a9b44. It supplies unchanged broad visual/layout/readability and provider timeout/rate/failure evidence, not current reruns.
- Cleanup/integrity/offline checks and SHA256SUMS.json substantiate closure. Pending human submission artifacts are separate from product verification.
