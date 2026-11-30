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

## D4-10 — origin shape (before next integrated review)

An origin is a §4-normalised domain OR a §4-normalised URL host. Host output may be a single label, contain underscore, or be an IP/IPv6 literal. Lowercase; remove one leading www. and one trailing dot as the rule specifies. Stored origin must already equal that result. Reject slash, whitespace, @, empty, colon outside a valid IPv6 literal, and unnormalised spelling with422 validation_failed and no destination change. `bogus` is an accepted single-label host; `not/a/domain` remains invalid. This replaces a strict domain-only reading for S15 candidate origins, not the §4 dossier-domain input contract.

The bounded pre-execution table is origin-shape-expectations.json. Apply changes consistently to all origin materializations in an otherwise valid real one-candidate export, so acceptance/rejection isolates shape; valid controls must roundtrip identically. Also replay derived origins/corroborated/since/member consistency and real earlier-stage host defaults. Preserve bracketless normalized IPv6 hostname spelling as produced by URL hostname extraction; the URL itself uses brackets. No broad arbitrary-URL fuzzer or new release gate is added.

F2 stays required: batch39→40 against its only39-unit dossier must reject atomically. At minimum batch spend cannot exceed the sum of lifetime spending of listed dossiers; exact equality to its own builds applies when membership is recorded. Do not require equality with all listed lifetime spending when existing work/later refreshes explain the difference.

R1 is closed BLOCK at f7fbbf941ba3c8563730575e8e7cf9d11b4a9b44. Its committed evidence is unchanged. This update is preparation only: no later implementation read or candidate run. Execute only after the complete integrated handoff, with any final origin-case instructions supplied there.

## D4-11/12 and malformed URLs — pre-execution coverage update

This supersedes D4-10's singular trailing-dot phrasing above: URL-host derivation lowercases, removes trailing dots and one leading www.; it does not apply the strict dossier-domain grammar. A backslash hostname is accepted exactly, never replaced by the citing page's host. News.test and wire.test copies of the same unserved Canonical `https://a\b.test/x` must both have origin `a\b.test`; one distinct source means corroborated=false. Stored origins with trailing dots reject422 because the engine no longer emits them. Missing origin on an imported older candidate derives from its URL using these same host rules: `https://X.test./old` and a new x.test source are one origin, so do not spuriously create corroboration or a corroborated_since threshold.

New bounded regressions under S02/S12/S14/S15, triggered by lead's concrete URL-handling gap: fake provider returns malformed result URL `https://[/p` alongside valid supporting evidence; malformed URL must be skipped and build remains ready with the valid evidence. Malformed/no-host Canonical is ignored when no host is extractable; a page whose own URL has no usable host is never read. Include a valid URL positive control, exact origin import/roundtrip control and self-state restart acceptance. No tests before integrated SHA. Core's 42-shape builder suite is supplementary evidence, not the independent oracle.

Lead reports the unbalanced-bracket handling is inherited in accepted stages1–3 and absent from the served mock; retain that as an inherited limitation without editing frozen stages. Closed R1 verdict is unchanged. Latest directions identify S4-R3 as the forthcoming review; execute only its complete exact-SHA handoff, not any intermediate branch.

## D4-13 — single emittability rule, before next candidate

R3 is closed/withdrawn BLOCK on F5, evidence d8ce38af5fc7dcb3476f84a47fbde75ab3d8bca5; its results and source copies remain unchanged. These are preparation expectations only. No next implementation is inspected or executed until lead supplies its exact integrated SHA.

D4-13 supersedes separate character-based origin rules: nonempty x is ordinarily valid iff host(build(x)) == x, where build wraps a colon-containing x in IPv6 brackets and otherwise prefixes `https://www.` to preserve exactly one www. removal. Engine host extraction lowercases the whole host, strips trailing dots, rejects whitespace and rejects IPv6 zones (`%`) or invalid IPv6. Preserve IPv6 spelling otherwise:2001:0db8::1 and2001:db8::1 are both valid outputs; do not add a compression/canonical-address gate. Header-domain outputs must satisfy the same emittability property.

Upgrade exception is narrow and candidate-specific: if host(candidate.url) is empty, a fallback origin is accepted only if it equals the fallback computed for that very URL by the shared upgrade function. Test valid old-stage export→upgrade→export→import/restart as positive; substituting another unusable URL's distinct fallback must reject422 atomically. An unrelated valid page cannot use this exception to admit uppercase IPv6, zones, trailing dots or slash-containing strings. Keep fallback separate from general emittability; do not impose undocumented fallback spelling before the integrated interface is known.

S02/S12/S14/S15 follow-up for confirmed F5, bounded before execution: replay original F5 and all30 shape-table controls; exact-emission/record/reload checks for backslash, percent, Unicode/IDNA spelling, dots, brackets and noncompressed IPv6; malformed/zone Canonicals ignored with valid evidence and own unusable URLs skipped; positive and mismatched-own-URL upgrade fallback. After integrated SHA inspect that import uses the single engine predicate, not another handwritten validator. Use fixed seed41313,4,096 generated URL/header/import strings, max256characters each and a30s outside bound for pure properties; every nonempty emitted URL/header origin accepted unchanged and every accepted ordinary string independently roundtrips. Label finite fuzz as sampled coverage, not proof. Use the small declared table through HTTP atomic imports; do not send thousands of fuzzed network imports. Refresh relevant fault sensitivity after passing controls, then only regressions affected by changed normalization/storage. No new release requirement beyond D4-13.
