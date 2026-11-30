# BLOCK — S3-R2

**Exact candidate:** `39d972cf0076a928027a215937198aa13d53f0d0`.
Scope: Stage3, full carried specifications/brief and decisions through D3-8, finite T01–T14 plan with explicit reuse. Clean detached clone at `/Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-s3-r2`. No product edits. Stage1/2 match s2-accepted; web tree matches R1 exactly.

## F3 — unknown candidate field returns500 on import

**Mandatory clause:** §10: invalid state must return422 `validation_failed` without changing the destination. Stage3 page candidates must name a defined field.

Start from a valid real-engine export; unchanged import returns204 and round-trips identically. Change only the first CEO page-version candidate's `field` from `ceo` to `bogus`. `POST /_test/import` returns **500 `internal_error`**, expected422. Destination remains unchanged and restoring the valid control succeeds. This is a response-validation failure, not state corruption.

Reproduction: `import_unknown_field.py`; `import-unknown-field.json/.txt` (17 assertion rows, one failed required-status assertion). The bounded T08 malformed-field gap was recorded before execution. `app/imported_fields.py:85–88` validates string shape but not field membership; `app/history.py:49` indexes the fixed field map and raises KeyError. This is the only new confirmed mandatory finding in this review.

## Prior findings and changed-risk controls

- **F1 resolved in measured cases:** original restart63 checks pass. First build35 confirmed units retained; refresh retains confirmed charges and any newly reserved calls. Actual HTTP arrival barrier independently records sent-but-unanswered calls: first build35→35, later refresh baseline41 plus41 new reservations gives82→82. Explicit500 refusals refund to0;429 refunds and re-reserves before retry, every observed retry gap>=1s. Last completed fields/state, original responses, export/import and repeated restart are preserved (107 checks).
- **Reservation sensitivity:** after the passing candidate barrier control, a disposable copy with the single charge-after-answer fault reports0 instead of35 before/after kill. Both spending assertions detect it. Candidate intact; `reservation-fault.json` is fault evidence, not a candidate failure.
- **F2 resolved in measured cases:** original three inconsistent imports reject422 atomically (31 checks). Expanded model probes cover feed from/to/type/date/time/missing/duplicate/seq, fields/candidate learned/retrieved, history, duplicated pages/candidates and mixed page dates (64 checks). D3-8 synthetic reversed-time build-order positive imports204, preserving first-gathering learned_at; it does not move the public clock backward.

## Current regression results

| Check | Observed |
|---|---|
| Eight-epoch temporal model |590 checks pass: versions, null/empty/omitted pages, executive changes, history/feed, equal-time offsets and values/as_of boundaries|
| Real accepted S1/S2/S3 upgrades |974 checks pass, including repeated identical-source feed comparison;27 entries both times, same rendered page maps|
| Failed old-stage / in-flight S3 export |108 checks pass; real failed S1/S2 preserve state/ids/replays, in-flight export restores prebuild state/spend/fields as §10 specifies|
| Current fixed sample epoch0 |888 checks pass;129/129 supported candidates,81 selected fields,942 external units,max80/build|
| 0/1/3 refusals |211 checks pass; raw0.1919/2.3012/6.7180s; required-wait union0/2.0206/6.1144s; adjusted0.1919/0.2806/0.6036s; minimum observed retry gaps1.0454/1.0442s|
| Actual50 HTTP builds,2CPU/3GiB |275 checks pass; maximum3.9844s(delay0)/3.9858s(delay0.9);129 candidates/81 fields,3982 aggregate external/stored units each,max80;20 refreshes coalesce with feed once in field order|
| 50 mixed reads/refreshes |19 checks pass; feed consistent and exactly once|
| Cancellation and persistence |42 corrected-driver checks pass; reset/import stop retries and stale writes, replacement survives kill; original arbitrary6s helper miss retained separately|
| Unanswered real HTTP |13 checks pass; terminates failed62.7865s,36 externally observed units,max80. Separate failed refresh62.1468s preserves ready fields/history/feed and adds36 units at its as_of boundary (44 checks)|
| Simulated budget flood |Passing control exactly80 units/15 renders/15 candidates, charged=independently counted calls; simulation explicitly labelled|
| Supplied isolated harness |Stage1 122/122, Stage2 12/12, Stage3 9/9 pass; slot free|

Current assertion artifacts contain **3446 rows,3445 pass and one F3 failure**. This excludes the deliberate fault, retained original reviewer-threshold miss, simulated budget result and harness counts. Raw rows and commands make the scope inspectable; counts are not a claim of exhaustive coverage.

## Reuse, quality and limits

`REUSE.md` identifies unchanged R1 evidence rather than claiming reruns: web/UI/layout/screenshots, independent metadata/executive boundary checks, pinned A/B efficiency rescore, epoch1 coverage classification and once-per-stage broad maintainability review. Current server integration, load, accounting, import and restart paths were rerun. B remains942/129/81 on epoch0; local proxy11.62963 units/correct field. R1's epoch1 Brightwater discovery miss and sample-tuned searches remain limitations. No live-provider or exhaustive-import-fuzz guarantee.

Focused changed-code inspection is in `CHANGED-CODE.md`. **Q1, quality only:** `NOTES.md:43–44` incorrectly says unanswered killed calls are uncharged; implementation and actual D3-7 checks correctly retain them. Fixing that documentation later requires a new candidate but does not create another functional blocker here.

Reviewer resource-label correction, expanded temporal fixture's extra3 units, cancellation watchdog correction and synthetic-versus-actual distinctions are retained in `REVIEWER-NOTES.md`. No full export or bearer token is saved. F3 occurred during harness; its response/atomicity is observed, with no timing claim. Current load runs were serialized apart from harness.

Offline submission/cleanup results are recorded in `CLOSURE.md`. Review ends with this BLOCK; next integrated candidate should replay F3 with its valid control first, then regress the changed import boundary. No later commit is covered by this verdict.
