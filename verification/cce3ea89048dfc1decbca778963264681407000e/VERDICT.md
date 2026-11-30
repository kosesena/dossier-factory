# PASS — S3-R3

**Exact candidate:** `cce3ea89048dfc1decbca778963264681407000e`.
Scope: Stage3 with all carried specifications/brief, D1–D10, D2 decisions, D3-1..8 and G1–G11; finite T01–T14 follow-up with explicit unchanged-evidence reuse. Clean clone: `/Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-s3-r3`. Stage1/2 remain frozen and match s2-accepted.

No unresolved mandatory finding in this finite review scope. PASS applies only to this SHA; later changes require a new review.

## F3 and Q1 resolved

**§5/§10 F3:** unchanged real-engine export imports204 and re-exports identically. Changing one page-version candidate's field from ceo to bogus now gives **422 validation_failed with destination unchanged**, rather than R2's500. Repro `import_unknown_field.py`,17 checks pass. `app/imported_fields.py:86` validates field membership before use.

Independent enum/shape matrix has69 invalid-model cases covering candidate field, executive title, title on an ordinary candidate, history field/type, feed field/type, build outcome, provider, kind, wrong JSON shapes and missing keys/envelope parts. All reject422 atomically; malformed/non-object JSON controls reject400. Valid controls still import204. **170 checks pass**, no5xx on held inputs. Candidate service logs contain zero unexpected-error or validation-backstop messages for these runs (`candidate-error-counts.json`): explicit checks rejected the finite matrix.

After the passing F3 control, a disposable single behavioral fault silently maps bogus to ceo. The same invalid import returns204 and the rejection check detects it. Candidate untouched. `import-fault.json` is sensitivity evidence, excluded from candidate totals.

**Q1:** NOTES.md:43–46 now states pre-send charging and retained in-flight cost, matching D3-7. Focused changed-code review found no additional requirement or quality issue; see CHANGED-CODE.md.

## Current checks

| Check | Result |
|---|---|
| F3 unknown field and valid/atomicity controls |17/17 pass|
| Original F2 temporal a/b/c |31/31 pass|
| Expanded temporal model |64/64 pass, including feed/history/versions/selection and D3-8 first-gathering build-order control|
| Enum/key/shape HTTP matrix |170/170 pass,69 invalid-model cases plus malformed-envelope/valid controls|
| Real accepted S1/S2 and S3 upgrades |974/974 pass: fields, candidates, history, feed, as_of/values, tokens/replays and repeated identical-source refreshes|
| Supplied unit suite |20 tests pass in disposable image container|
| Isolated harness |Stage1 122/122, Stage2 12/12, Stage3 9/9 pass; slot released|

**1256 current independent assertion rows, all pass**, excluding the deliberate fault, incomplete reviewer-proxy run, supplied unit/harness counts and reused evidence. No proof of exhaustive malformed-input handling is claimed.

## Feed-count observation and reviewer correction

Current fixed-source replay gives26 entries twice; R2 gave27 twice. Comparing retained public source dossiers identifies exactly one selected-value difference: accepted-S1 ferncliff-foods.test founded_year2013 in R2 versus2015 in R3. Both refresh to2015; only R2 emits that2013→2015 entry. All other unnumbered feed entries match. `source-variation.json` demonstrates input-driven count variation in our recorded runs. It does not reconstruct the builder's unavailable original source exports, and no Stage3 nondeterminism was reproduced.

The initial upgrade attempt stopped on a30-second reviewer watchdog when its host-routed audit proxy had two65-second upstream timeouts. Partial evidence is retained. The candidate eventually completed; prompt-provider timing conditions were not met. Replacing only the reviewer proxy route with the direct Docker network yields the complete974-check pass. See REVIEWER-NOTES.md; no product fix or unsupported timing finding is attributed to this correction.

## Reuse and limits

Exact diff confirms unchanged research, builds, storage, history, web and dependencies. REUSE.md links R2's passing reservation/refund/restart, current-cost sample,50-build load, feed concurrency, cancellation, unanswered-call and budget controls; R1/R2 visual/UI/efficiency and broad maintainability evidence remain applicable. These are **reused, not rerun**. Current import/upgrade paths and harness were rerun because those changed.

B remains942 units/129 correct candidates/81 selected fields on fixed epoch0; local proxy11.62963 units/correct field. The prior epoch1 Brightwater discovery miss, sample-tuned queries, inherited historical-export limits and mock-only scope remain explicit. No live-provider or arbitrary-load guarantee. Existing deliberate temporal/spending faults are reused for unchanged rules; current import fault is refreshed.

All50 application files in the actual candidate image match the clean checkout hashes. No product edits. No stage4 specification/log read. Offline check and exact owned-resource cleanup are recorded in CLOSURE.md. Human submission artifacts remain outside this PASS.
