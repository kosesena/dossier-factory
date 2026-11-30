# Stage 3 independent preparation

No Stage 3 implementation or builder tests were read and no candidate executed while preparing these files. Earlier stage code remains frozen. This is a review kit, not a PASS.

- `plan.md`: finite T01–T14 clause-linked checks and stop condition.
- `support_oracle.py`, `selection_oracle.py`, `rate_oracle.py`, `http_base.py`: independent helpers reused from this run's Stage 2 preparation. Their legacy six-field routines are not a Stage 3 verdict; new temporal drivers use the appropriate seven-field expectations.
- `temporal_oracle.py`: independent A.1 executive extraction, Effective/UTC-date metadata, per-title selection, two-time bookkeeping, page replacement, history/feed and historical snapshots.
- `oracle_checks.py`: hand-computed boundaries. D3-6 resolves disappearance history.learned_at as build time while the unknown current field retains null.
- `prepare.py`: regenerates full sample expectations with source hashes and an eight-epoch controlled corpus. It reads browser prose, never key.json support labels or product code. Exactly twelve sample companies are required to prevent a wrong path silently yielding an empty baseline.
- `expected-epoch0.json`, `expected-epoch1.json`: complete candidate sets/selected outputs including executives and true_from; these are corpus upper coverage expectations, distinguished from actual served evidence during review.
- `temporal-corpus/`, `expected-temporal.json`: a below-budget sequence with forward changes, backdating, empty versions, null dates, repeated values, omitted URLs and equal-time builds. Each expected snapshot is frozen before product execution.
- `temporal_review.py`: black-box HTTP sequence with external watchdogs, historical boundary checks, feed pagination and external mock spend. It requires an exact integrated SHA and separate reviewer-owned service/mock instances.
- `restart_review.py`: idle SIGKILL/start helper using only an explicitly named reviewer-owned container's resolved ID; compares public temporal answers. In-flight kill, clock/password/replay checks, reset/import recovery and complete upgrade orchestration remain candidate-dependent adapters, not executed checks.

## Preparation commands

From `/Users/kosesena/Desktop/dossier-factory`:

```sh
python3 band-work/run-4/verify/s3/oracle_checks.py
python3 band-work/run-4/verify/s3/rate_oracle.py
python3 band-work/run-4/verify/s3/prepare.py
python3 -m py_compile band-work/run-4/verify/s3/temporal_oracle.py band-work/run-4/verify/s3/temporal_review.py band-work/run-4/verify/s3/restart_review.py
```

Candidate-only command (do not run until lead supplies SHA and candidate-owned ports):

```sh
python3 band-work/run-4/verify/s3/temporal_review.py --service http://127.0.0.1:SERVICE_PORT --mock http://127.0.0.1:MOCK_PORT --expected band-work/run-4/verify/s3/expected-temporal.json --out band-work/run-4/verify/s3/REVIEW/temporal.json --sha FULL_INTEGRATED_SHA
```

Mock must mount `temporal-corpus` at `/data/corpus`, use local dummy credentials and have weather off. Its public health endpoint is `/_mock/health`. No resources are started by preparation. Runtime candidate reports must reconcile wire operation pricing separately; the temporal sequence logs mock-external units without claiming that mocked cost labels alone prove rendered-operation pricing.

## Current measurement boundary and limitations

Renew Stage 3 comparison baseline: epoch0 has 129 candidates/81 selected fields/25 executive members/10 contested fields; epoch1 has 132/81/25/11. These corpus counts are not observed product correctness. Freeze variants, workload hashes, starting state, failure conditions and wire prices before replay; label cost per independently correct field a local proxy. A cheaper variant must preserve complete correct candidate sets and all mandatory behavior.

D3-5 chooses B (builder b9c2d55): baseline A and B reportedly retain the same sample outcomes while B trades three searches for one more render, both spending to the cap. Reported 28/28 executives means candidates, not the 25 selected members in the independent oracle. Pinned evidence and integrated SHA remain prerequisites for independent replay. The reported epoch1 131/132 coverage and non-sample discovery risk are not independently classified failures. D3-6 is recorded in plan and oracle; no interpretation remains pending from this preparation.

Full candidate execution, actual restart behavior, supplied harness, new temporal state-validation adapters, UI executive presentation and screenshots, concurrency, complete upgrade orchestration, and deliberate temporal-fault sensitivity remain unexecuted. Earlier drivers can be reused only after judging unchanged contracts/paths; earlier PASS does not cover new persistence code.

Preparation correction: the first sample-generation command addressed a nonexistent parent path and emitted zero-company JSON. The path was corrected and an exactly-twelve assertion added before freezing outputs; both outputs were regenerated and checked. This was a reviewer setup issue, not a candidate observation.

No credentials, tokens or full exports are persisted. No Stage 4 files were opened. No harness slot is held.
