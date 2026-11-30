# PASS — S4-R4

**Exact candidate:** `6f3b582e0c670b840b55a1cff2bb2183f99bf5de`.
**Reviewer:** verify. Clean detached clone; no product edits. All stage4/3/2/1 specifications, notes/brief, carried decisions and D4-1..13/G1–G14 apply. Stages1–3 match s3-accepted.

F5 is resolved. No mandatory failure remains in this finite review. PASS applies only to this SHA, with the explicit evidence reuse and coverage limits below; it is not an official hidden-test result or completion of the human submission artifacts.

## Reproductions and changed origin rules

§10 and D4-13: a valid real-engine export imports204 identically. Ordinary lowercase IPv6 `2001:db8::1` imports204 and roundtrips; consistently replacing it with `2001:DB8::1` gives422 validation_failed and leaves the destination unchanged. The complete30-case HTTP table passes134 assertion rows, covering zones, trailing dots, case, percent/Unicode spelling, www., backslash and allowed noncompressed IPv6. See origin_matrix.py, origin-shape-expectations.json and origin-matrix.json/.txt.

D4-13's exception is confined to a candidate's own unusable URL. A real accepted-S3 build with `https://[fe80::1%25en0]/old` upgrades to its own fallback, exports/imports identically and survives disk restart. Another URL's fallback, uppercase IPv6 and slash-origin mutations reject422 atomically; an ordinary emittable origin remains permitted. fallback_review.py/fallback.json:47 rows pass.

Original F1 invalid-origin and F2 impossible batch-spend reproductions pass17/18. F4 actual HTTP backslash/double-dot/ignored-Canonical persistence plus real-S3 `X.test.`→new `x.test` upgrade passes188. Eight emitted-host actual build/export/import/restart controls pass23. Candidate engine origins remain unchanged at recording; copies of one source remain one origin.

Independent emittability_review.py uses seed41313 and4096 bounded generated/named strings, comparing engine URL/header output and import acceptance against the separate reviewer model. All18,090 comparisons pass, including844 distinct emitted origins, full-document imports and selected actual SQLite reloads. The own-URL exception is checked separately. This is finite sampled coverage, not proof. After that passing control, a disposable fault accepting lowercase(origin) instead of exact equality produces failures in both the independent acceptance predicate and whole-document checks. fault-sensitivity.json records the detection; the temporary source was removed and candidate stayed intact. Core's supplied seeded s4_regress_emittable.py also passes, but does not substitute for this independent model.

## Current affected regressions

| Check | Current result |
|---|---:|
| Controlled lineage/lookalike/canonical/scope | 63 pass |
| Pure lineage/investor rules | 153 pass |
| Standing origins and current-member join/removal/rejoin | 401 + 401 pass |
| Malformed/empty/zone result and Canonical URL controls | 40 pass |
| Import shape/malformed envelope | 47 pass, no5xx |
| Batch ownership/spend import model | 74 pass |
| Real accepted S1/S2/S3 upgrades and S4 roundtrips | 254 pass |
| Failed/in-flight exports | 139 pass |
| Current UI journey/build/refresh/retry | 182 pass |
| Same-open-browser real S3 upgrade | 17 pass |
| Supplied unit suite | 48 pass |
| Isolated harness stage4 | 122/12/9/10 pass, claims4 |
| Isolated harness `--all` | folders1/2/3/4 claim1/2/3/4 |

Held ordinary and fallback import inputs produced no5xx; eight current service logs contain no unexpected/error-handler traces. The actual HTTP table verifies atomic rejection, while the larger pure property verifies parse acceptance and exact roundtrip. The malformed-URL driver uses a fake gateway around the real engine and makes no HTTP/billing claim.

Result-inventory.json records6,828 current assertion rows:6,824 pass and4 are the previously classified sample coverage notes below. The18,090 property comparisons, supplied suites and deliberate-fault results are reported separately. Counts are assertions, not independent statistical samples. COMMANDS.md and commands-*.json give commands, conditions and external bounds. Reviewer setup errors (missing member-provider launch and incomplete mock lineage fixture) were corrected and retained separately; neither was a product failure.

## Current economy and discovery coverage

Frozen comparison: all12 sample companies, both epochs, identical initial state/pricing; independent eight-field support, selection, origins, members and temporal checks; cost from external mock logs. Current engine replay:

| Variant | External units | Correct candidates | Correct fields | Units/correct field |
|---|---:|---:|---:|---:|
| A chosen baseline | 1832 | 308 | 185 | 9.90270 |
| B skip unpromising snippets | 1490 | 308 | 185 | 8.05405 |
| C omit wording searches | 1796 | 301 | 185 | 9.70811 |
| D combine B/C | 1391 | 301 | 185 | 7.51892 |

This is a **local proxy**, not an official score. B remains nonqualifying under D4-9/B2's browser-only evidence counterexample; equal observed sample outcomes do not override that requirement. C/D each lose7 baseline candidates and do not qualify. Full per-company/epoch outcomes, candidates, origins, members, metadata and external calls are in efficiency.json. All2082 economy assertions pass.

Current HTTP sample epoch0 reaches152/153 corpus candidates and93/93 selected fields at916units; epoch1 reaches156/158 and92/93 at916. The missing Brightwater investor URL in both epochs and funding URL in epoch1 appear in neither current returned nor cited provider logs (sample-coverage.json). These are the same R1/R3 discovery notes, not reached-evidence loss or new mandatory failures. Sample-tuned shares, research omission below share60 and stranded unused shares remain accepted D4-9 planning limits.

## Reuse, visual review and maintenance

Only origins.py, research/lineage.py, their tests and documentation changed from R3. Unchanged builds/storage/history/selection/budget/provider/web/dependencies justify reuse of R3 reservation/refund/kill, concurrency, cancellation and actual50-build/load evidence, including its possible shared-host contention timing qualification. Unchanged provider-failure/rate/unanswered and broad visual/layout evidence remains inherited from the explicitly cited R1/R3 reviews. These were **not rerun** for R4. See REUSE-AND-INSPECTION.md and prior verdicts under b7b0aae... and c5f409a...; do not reinterpret reused timings as uncontended baselines.

Current build-starting UI flows and same-browser upgrade pass. Current dossier screenshots at1280/768/375 were inspected against the brief; no new miss. R1 layout333 and unchanged-screen visual findings are reused. Focused changed-code inspection confirms one engine emittability predicate, a narrow shared upgrade fallback, removal of duplicate host character rules and dead imports. Q1 is resolved by the distinct non-Docker RUN.md paragraph. File/line checklist and remaining accepted limits are in REUSE-AND-INSPECTION.md.

Remaining D4-13 limits: no page text at import to authenticate an otherwise emittable origin; a hand-edited unusable-URL candidate can use its own fallback without an upgrade marker; IPv6 spellings are not recompressed. Earlier accepted stages' unparseable-URL handling remains an inherited reported limitation, not a change to those frozen stages.

## Closure

All21 exact-owned test containers and the network removed; no other runtime resources touched. Both harness modes completed and the slot is free. Candidate clone remains clean; artifact hashes are in manifest.json. The offline submission check before evidence commit reports only the four pending human artifacts: README.md, FACTORY.md, room.json and dossier-runway.com.json. No evidence-caused submission finding. Review ended.
