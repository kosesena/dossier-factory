# Stage 4 independent preparation

No Stage4 implementation or builder tests were read. No candidate was run. All sources remain under run-4; accepted stages1–3 are untouched. The full S4 and carried spec/brief files were read before this preparation. `plan.md` fixes S01–S19 and the stop condition.

## Files and boundaries

- `lineage_oracle.py`: normalized lineage headers, own downgrade, canonical/first-publisher/lookalike origin resolution, investor sentence support/membership/selection/date/change typing, current and standing origins, eight-field temporal model, independent two-level reservation arithmetic. Imports only reviewer modules copied from this run's S3 preparation.
- `oracle_checks.py` / `oracle-results.json`: 125 hand-computed checks, all pass. D4-6 removal/join/rejoin cases, D4-7 sticky batch closure/refund controls, and D4-8 original-only versus evidence-original controls are pinned expectations.
- `support_oracle.py`, `selection_oracle.py`, `temporal_oracle.py`: frozen reviewer support/ranking/temporal foundations. No supplied support labels, Facts values or submission code determine outcomes.
- `prepare.py`, `expected-epoch0.json`, `expected-epoch1.json`: complete sample browser-evidence expectations for 12 companies. Epoch0:153 candidates,93 selected fields,24 investor candidates,19 investor members,25 executive members,18 currently corroborated fields. Epoch1:158/93,26 investor candidates,21 investor members,25 executive members,19 currently corroborated fields. These are full corpus ceilings, not claims of discovery within a budget. Static selected fields are before build-time/standing-history assignment, not complete API response fixtures.
- `lineage-corpus/`, `expected-lineage.json`: eleven candidates from seven evidence pages; syndicated duplicates, lookalike rank downgrade, own/filing investor members, independent origins and a four-link original chain. Full fetch cost fits comfortably under80.
- `scope-corpus/`, `expected-scope.json`: D4-8 paired epochs. An original's funding/investor prose is first lineage-only (no candidates/version), then searchable evidence (candidates/version admitted); CEO origin resolves through it in both epochs.
- `standing-corpus/`, `expected-standing.json`: seven ready builds spanning current/standing disagreement, accumulation, unchanged value/history, value replacement, disappearance, return and renewed corroboration; expected eight-entry feed and historical values. Partial-member removal/join/rejoin expectations are separately hand-checked under D4-6.
- `batch_review.py`: prepared HTTP validation (including budget type precedence), cap boundaries, 20 identical concurrent retries, owner isolation, original-body replay and existing-dossier no-work controls. No allocation order is assumed. Logs external completed-call cost aggregates, never private exports/tokens.
- `standing_review.py`, `temporal_review.py`, `http_base.py`: bounded HTTP temporal sequence adapter with whole-field checks, history/feed, as_of/values and external spending. Reused helper labels may say S3/seven fields; comparison uses the full supplied eight-field expected document. Only reusable base methods are used; the base's old stage1 citation/cost routines are not Stage4 checks.
- `preparation-results.json`: source/fixture/expectation hashes and summary. Expected JSON is regenerated from the independent model, not copied from product results.

## Commands already run (preparation only)

```sh
python3 -B /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/s4/oracle_checks.py
python3 -B /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/s4/prepare.py
```

All prepared Python files are parsed with `ast.parse`; no HTTP driver was executed. The first temporal self-check helper mistakenly made two separate versions for two fields on one URL in the same build. Its failing output is retained as `oracle-results-fixture-error.json`; grouping those fields into the one required page version fixes the helper. This was preparation error, not product evidence.

## Pending before dependent execution

No interpretation remains pending. D4-6 evaluates current members only: removing weak Ben restores Ana's earlier threshold; rejoining starts fresh. D4-7 closes the batch on its first shared-budget refusal, even if a smaller call could fit later or an in-flight refusal returns units. D4-8 excludes lineage-only originals from candidates/page versions. D4-9 permits share-based planning under the binding caller budget; hitting a share does not close the batch. Share<60 research omission, sample tuning and unused stranded shares remain disclosed planning limits. Core's report is builder evidence only and has not been inspected or run.

The integrated candidate SHA is also pending. Candidate-dependent work remains: actual provider arrival barriers/shared batch cost attribution and restart orchestration, full provider-failure matrix, bounded malformed import adapters based on opaque export shape, S1/S2/S3/S4 upgrade orchestration, UI races/screenshots/visual review, actual50-build/batch timing, pinned efficiency replay, deliberate-fault demonstration and maintainability sweep. Preparation is not PASS and does not replace these checks.

## Execution template after handoff

Run from a clean exact-SHA clone with disposable service/mock containers. Choose unique owned names and ports, direct Docker-network mock routing, and no overlapping timing workloads. Never run against builder containers. Both drivers replace throwaway state.

```sh
python3 -B batch_review.py --service http://127.0.0.1:SERVICE --mock http://127.0.0.1:MOCK --expected expected-epoch0.json --sha FULL_SHA --out batch-results.json
python3 -B standing_review.py --service http://127.0.0.1:SERVICE --mock http://127.0.0.1:MOCK --expected expected-standing.json --sha FULL_SHA --out standing-results.json
```

The first mock uses the sample corpus; the second uses `standing-corpus/`. Provider requests still go only through candidate WebRouter. No live credentials or live provider calls. Harness stage4 and final `--all` are future checks; no harness slot has been taken.
