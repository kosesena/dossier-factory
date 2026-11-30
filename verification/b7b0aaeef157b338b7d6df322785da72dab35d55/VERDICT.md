# BLOCK — S4-R3

Candidate **b7b0aaeef157b338b7d6df322785da72dab35d55**, checked from a clean detached clone. Core5cef8b48be620960a450e272dd900c28f76afff3 plus product488386734a8ad33888b1c563192ac58cc84f9fa4. Stages1–3 match s3-accepted exactly. No product edits. This verdict applies only to this SHA.

## Mandatory finding F5 — Uppercase IPv6 origin is accepted without normalization

**Clauses:** §10 requires invalid state to reject with422 validation_failed and leave the destination unchanged. D4-10/11 require stored origins to have the engine's normalized form, including lowercase. **Expected:** an origin `2001:DB8::1` rejects422 atomically; its lowercase form `2001:db8::1` is valid and imports204 identically.

**Observed:** after a valid real-engine export/import204 control, change its single semantic origin consistently in page-version candidates and derived field origins to `2001:DB8::1`. POST /_test/import returns204 and the export changes, instead of422/unchanged. The lowercase IPv6 positive passes. The exact candidate engine independently maps both `https://[2001:DB8::1]/x` and the lowercase URL to `2001:db8::1`, so uppercase is not the form this engine emits.

Source explanation: stage-4/app/origins.py:25–30 returnsTrue for a syntactically valid IPv6 address before applying the lowercase requirement at line31. This is a normalization validation gap, not a disagreement about whether IPv6 hosts are permitted. The mutation changes one semantic origin everywhere it is materialized, preserving the remaining selection/history relationships. Valid state was restored between probes and at the end.

Reproduce with `python3 origin_matrix.py` after README.md setup. The21-case table was recorded before execution; origin-matrix.json/.txt contains98 checks, with exactly the rejection and atomicity rows for uppercase IPv6 failing. `ipv6_engine_control.py`, ipv6-engine-control.json/.txt substantiate the engine spelling. No full private exports or tokens are written.

## Fix replays and current regressions

S4-R2 b16f978 was withdrawn before any verifier clone/build/test; WITHDRAWN.md under its SHA records that boundary. R3-PLAN.md fixes this finite review's scope and stop condition before candidate execution. R1 remains closed at evidence f7fbbf941ba3c8563730575e8e7cf9d11b4a9b44.

| Area | Current result and evidence |
|---|---|
| Original F1/F2 | import-origin17 and import-batch18 pass, with valid real exports and422 atomic rejection. Batch-model74 additionally checks ±1, first-build ownership/duplicates, later-refresh exclusion and mid-batch import→refresh→restart. |
| F4(a)–(g), D4-11/12 | hosts188 pass: two copies of backslash/double-dot Canonicals remain one origin, ignored unusable Canonicals use the next rule, actual SQLite reload/export/import/replay, real accepted-S3 X.test. upgrade then x.test gathering. host-property23 passes on eight emitted host shapes. Malformed URLs32 pass with fake gateway/real engine, explicitly not a network measurement. The finite property set is not a proof over every possible URL. |
| Lineage/investors and corroboration | controlled63, pure-rules153, standing401 and members401 pass. Complete fields/history/feed/as_of/values compared to independent fixtures; member join/removal/rejoin thresholds retain D4-6 behavior. |
| Batch validation/concurrency | batches340, edges73, concurrency278 pass, including budget type precedence, owner/replay/existing-work paths, overlapping batches with errors/429/delay and exact-once feed. |
| Persistence/cancellation | actual HTTP arrival-barrier batch-restart88 and idle-cancel71 pass. In-flight reservations retained; refunds/retries reconciled, second restart does not count twice, cancellation survives replacement/restart. |
| Upgrades/import robustness | real accepted-S1/S2/S3 plus S4 roundtrips254 and failed/in-flight export controls139 pass. Existing invalid-model matrix47 passes; no5xx on held import inputs. F5 is an incorrect204, not a500. Current service error scan finds no matching internal-error/backstop/traceback lines. |
| Actual constrained load | 2CPU/3GiB,50 individual builds max2.80762s/4.94907s and one50-domain batch max3.07632s/5.75907s at delay0/.9. Each run3842 external/stored units,max78/build,93 correct fields/152 supported sample candidates. All POSTs<5s and builds<10s. load50:782 pass; resource-limits.json records actual Docker limits. |
| UI/visual | current UI182 and same-open-browser accepted-S3 upgrade17 pass. Current dossier screenshots inspected at1280/768/375; no new brief miss. R1 layout333 and broad visual review reused after exact unchanged-web/style/dependency diff. See VISUAL-REUSE.md. |
| Fault sensitivity | Passing malformed32 control then disposable URL-filter bypass produces8 failures. Passing record/SQLite/import10 control then disposable origin substitution produces4 failures, incorrectly splitting one source. Copies removed; candidate intact. Earlier unchanged shared-budget fault demonstration is reused from R1. |
| Supplied checks |40 tests pass. Isolated stage4 harness122/12/9/10 passes and claims4; --all folders claim1/2/3/4. Reports and summaries included. |
| Changed-code inspection | CHANGED-CODE.md records focused review; broad R1 maintainability sweep reused. F5 is the only new mandatory finding. RUN.md:3 Q1 remains the carried documentation-only item. |

Result-inventory.json contains8,379 current assertion rows:8,373 pass;2 failed rows establish F5 and4 rows are the already-classified sample discovery/selected-coverage limits below. Faulted-copy results and supplied checks are separate. Rows are assertions, not independent statistical samples.

## Current independent research economy

Comparison boundary and hashes frozen before this replay in comparison-boundary.json:12 companies × epochs0/1, fresh mock per company, fixed price table, no artificial failure/delay, eight-field support/origin/member/temporal evidence. Each measurement reconciles reserve deltas against the external mock log. This is engine execution through the local mock, not live-provider production performance. The denominator is independently correct selected fields; required candidate loss is checked separately.

| Variant | External units | Correct candidates | Correct selected fields | Units/correct field, local proxy | Decision |
|---|---:|---:|---:|---:|---|
| A chosen |1832|308|185|9.90270|Fixed baseline |
| B |1490|308|185|8.05405|Nonqualifying under D4-9/B2 completion ruling |
| C |1796|301|185|9.70811|Loses7 candidates |
| D |1391|301|185|7.51892|Loses7 candidates |

All2,082 current independent comparison assertions pass. Full per-company outputs, candidates/origins/versions and paid mock calls are in efficiency.json. Same configs/outcomes as R1; no cheaper qualifying variant is inferred from B's sample equality. No official score claim.

Current sample HTTP epoch0 yields152/153 corpus candidates and93/93 selected fields at916units; epoch1 yields156/158 and92/93 at916. Missing Brightwater investor URL (both epochs) and funding URL (epoch1) do not appear in current provider logs; these remain the R1 discovery coverage notes, not new mandatory failures. See sample-coverage.json and sample-epoch*.json. Sample-tuned shares, research omitted below share60 and stranded-share limitations remain accepted D4-9 planning choices.

## Reuse, limits and closure

Unchanged provider retry/cost/timeout code and the completed R1 failure/rate/unanswered tests are reused explicitly: failure85, rate283 and unanswered13 (62.69694s at36units) were not rerun here. Current changed storage is covered by load, refunds/concurrency, arrival barriers and cancellation. R1 broad layout/visual/maintainability evidence is supporting evidence, not claimed current execution. Inherited malformed-URL behavior in accepted stages1–3 remains a builder-reported expectation; it was not deliberately executed on those frozen stages.

REVIEWER-NOTES.md records the pre-execution table refinement and corrected preliminary harness-status update. No fixture or reviewer error is counted as a product failure. All owned containers/network and disposable fault sources are removed; cleanup.json and integrity.json record closure. Harness is free. Offline submission check before commit/closure reports only pending human README.md, FACTORY.md, room.json and dossier-runway.com.json. Those submission artifacts remain outstanding.

Next integrated candidate: replay F5 first with lowercase IPv6 and engine-emission positive controls, then changed-origin/import/restart regressions. Prior fixes F1/F2/F4 pass on this exact candidate; later product commits are unreviewed.

Post-review condition note: TIMING-ADDENDUM.md audits a delayed builder overlap report using saved timestamps only. Timings are observed under possible shared-host contention; no checks reran and this BLOCK is unchanged.
