# BLOCK — S4-R1

Candidate **c5f409a582b17aa3c9957c5e00a7b0e40a66a16a**, independently checked from a clean detached clone. Integrated core6f22c60 (engine0a013c5) and product25489ae. Stages1–3 exactly match s3-accepted. No product edits. This verdict applies only to this SHA.

## Mandatory findings

### F1 — An invalid origin domain imports successfully

**Clauses:** stage1 §10 rejects invalid state with422 validation_failed and leaves destination unchanged; stage4 Origins defines origin as a normalized domain. **Expected:** malformed domain rejected atomically, even when derived origin arrays are internally consistent. **Actual:**204 and changed public state.

Start with a valid real-engine export from scope-corpus epoch0 (one evidence candidate); its unchanged import returns204 and re-exports identically. Replace its origin with `not/a/domain` and update the matching derived origins arrays consistently. Other values, rank, dates, history and spending remain unchanged. Import returns204; the public dossier now exposes that malformed origin. Restore the valid document afterwards.

Reproduce: `python3 import_origin.py` after the setup in README.md. Evidence: import-origin.json/.txt, including17 assertion rows and the two failed rejection/atomicity rows. Source explanation: stage-4/app/imported_fields.py:101–102 checks only nonempty origin, not domain validity. The reproduction changes one semantic origin everywhere it is materialized; it does not rely on a mismatch between redundant copies.

### F2 — Batch charges can exceed every associated dossier's lifetime charges

**Clauses:** stage1 §10 invalid-state atomic rejection; stage4 Batches says each batch build's cost is also included in its dossier's spent_units. **Expected:** an impossible batch/dossier cost relation rejects422 atomically. **Actual:**204 and changed public batch total.

Create a one-domain batch for a new dossier, budget80. It completes with39 external units,39 batch units and39 dossier units; valid export/import control returns204 identically. Change only `state.batches[0].spent_units` from39 to40. Import returns204 and GET batch reports40 while its only dossier still reports39 lifetime units. No prior builds, unrelated domains or refreshes explain the extra unit. Restore valid state afterwards.

Reproduce: `python3 import_batch.py`. Evidence: import-batch.json/.txt,18 assertion rows with two rejection/atomicity failures. Source explanation: stage-4/app/snapshot.py:197–208 validates ranges/references but not this impossible cost relationship. This finding does not demand that every batch total equal all dossier lifetime totals; existing work and later refreshes can legitimately differ.

## Completed review

S01–S19 was frozen before implementation inspection; plan.md records the one bounded follow-up hypothesis and its result. Assertion rows are checks, not independent statistical samples.

| Area | Current result / evidence |
|---|---|
| Lineage, own/lookalike, hops, originals, investors | controlled63 and pure153 pass; full candidate/origin/rank support checked on both sample epochs. D4-8 original-only versus gathered-original pair passes. |
| Standing/current origins, member removal/rejoin | standing401 and members401 pass, including full fields/history/feed/as_of/values and D4-6's restored earlier threshold. |
| Batch validation, ownership, replays, existing work | batches338 and batch-edges74 pass, including20 identical requests, budget type precedence, key1/255, existing building/failed. |
| Shared budget and concurrency | batch-concurrency276 pass; eight overlapping batches under no fault/delay/error/429, plus mixed50 reads/refreshes and exact-once eight-field feed. Simulated budget boundary21 passes, clearly separate from actual HTTP. |
| Restart/cancellation | batch-restart88 and idle-cancel71 pass; actual arrival barriers, answered/in-flight reservations, caps, repeated restart, reset/import cancellation. |
| Upgrades/export/import | real S1/S2/S3 and separate-instance S4 roundtrips254 pass; failed old/in-flight snapshots139 pass; invalid-model matrix47 pass/no5xx. F1/F2 remain separately failing valid-state relationships. |
| Provider failures/rates/termination | failure matrix85 and rate283 pass. Unanswered HTTP terminates failed in62.69694s,36 external/reserved units, within90s reviewer watchdog;13 rows pass. The10s bound assumes provider answers within1s and does not apply to this deliberately unanswered case. |
| Actual load,2vCPU/3GiB | load50:782 pass. Fifty separate HTTP builds max4.12606s (delay0),5.32893s (.9); one50-domain batch max4.92054s (0),6.94733s (.9). Each run3842 independently reconciled units, max78/build,93 correct fields/152 supported sample candidates. All requests under5s, builds under10s. |
| UI/visual | UI182, layout333, same-open-browser accepted-S3 upgrade17 pass on current engine. Eleven states × ten widths, screenshots and palette contrast inspected. See VISUAL.md. |
| Deliberate faults | Passing candidate controls then disposable First-Published-By priority fault and shared-budget admission bypass are detected. Budget fault sends150 units against small caps; simulation only. Both disposable sources removed; candidate untouched. |
| Supplied checks |33 unit tests pass. Isolated stage4 harness122/12/9/10 passes; --all reports accepted folders claiming1/2/3/4. Harness reports/counts committed. |
| Maintainability | One finite sweep completed; F1/F2 remain the only mandatory findings. Q1 RUN.md:3 “without Docker” before Docker instructions is a documentation note. See MAINTAINABILITY.md. |

## Independent research economy

Frozen sample12 companies × epochs0/1, unchanged corpus/pricing, reset per build, all eight fields and candidate/member/origin/temporal metadata. Costs come from independent mock logs; supported outcomes are independently derived, not supplied Facts/support labels. Both engine strategy replay and independent rescore reproduce:

| Variant | External units | Correct candidates | Correct selected fields | Units/correct field (local proxy) | Decision |
|---|---:|---:|---:|---:|---|
| A chosen |1832|308|185|9.90270|Fixed baseline |
| B |1490|308|185|8.05405|Still nonqualifying by D4-9/B2 completion ruling |
| C |1796|301|185|9.70811|Loses7 candidates and corroboration |
| D |1391|301|185|7.51892|Loses7 candidates and corroboration |

This denominator covers all12 companies and differs from the builder's six keyed companies. Epoch0 observed152/153 candidates and93/93 selected fields at916units; epoch1 observed156/158 and92/93 at916. Missing Brightwater lookalike investor (both) and epoch1 funding are discovery limits: their URLs were neither returned nor cited. They remain quality/coverage notes, not invented mandatory failures. Required evidence loss disqualifies C/D even though selected-value counts are unchanged. Threshold/sample tuning, share<60 research omission and stranded share limits remain documented D4-9 choices. No live-provider or official economy metric claim.

## Review boundaries and closure

REVIEWER-NOTES.md distinguishes corrected fixture/instrumentation/scoring errors and the nondiagnostic holdback hypothesis from product findings. Corrected efficiency rescore normalizes equivalent timestamps on the same recorded measurements;2082 rows pass. Prior Stage3 clock-boundary evidence is supporting context, not claimed rerun. The finite review is not exhaustive fuzzing or a guarantee on undiscovered corpora.

All owned review containers/network and disposable fault copies are removed (cleanup.json); clone/result cleanliness and accepted-stage equality recorded. Harness slot is free. Offline check before evidence commit and at closure reports only pending human README.md, FACTORY.md, room.json and dossier-runway.com.json. These submission artifacts remain outstanding.

Next integrated candidate: replay F1/F2 first with valid real-engine/S1/S2/S3/S4 controls, then regress changed import/batch persistence relationships. Later product commits are not covered by this verdict.
