# BLOCK — S3-R1

Candidate: **b6aafe5476ff7286f4f553bdd503f63143dcb491**. Independently reviewed from a clean detached clone. Stage 1 and Stage 2 match s2-accepted. This verdict applies only to that candidate, not later commits on main. No product edits.

## Mandatory findings

### F1 — confirmed provider spending disappears after abrupt restart

Clause: Stage 1 §8 (`spent_units` totals every provider call for the dossier), §9 charging, Stage 3 Restarts / D3-4. Rolling fields back to the last completed state does not erase already incurred charges.

Actual HTTP/container reproduction: `restart_spending.py`, after `temporal_review.py`, against the exact candidate with 2 CPUs/3 GiB. Delay extracts eight seconds; wait for completed, externally logged search/research charges; SIGKILL only the reviewer-owned service; restart the same container filesystem. First build: 35 units before kill, 35 confirmed by mock, **0 after restart**. Later refresh: completed baseline38, 73 before kill (35 new confirmed), **38 after restart**. Expected at least35 /73 respectively. These are lower bounds: no assumption about still-in-flight calls is necessary to prove the loss. Healthy in1.1048/1.1677s; fields/state and original idempotent response survive. Idle positive control preserves16 public answers and is healthy in1.2036s.

Evidence: `restart-spending.json`, `.txt`, `restart_spending.py`, `restart_review.py`. Source: `stage-3/app/builds.py:32` increments only in-memory running units; storage serialization commits completed state, not that spending. 63 assertions, two failed spending assertions.

### F2 — inconsistent temporal imports accepted and stored

Clause: §10 invalid state must produce422 `validation_failed` atomically; Stage 3 Two times, page versions and Changes relationships.

`import_temporal_checks.py` starts with a valid real-engine two-build export and verifies its round trip. Change only one relationship, restoring the valid state between cases:

1. First hq_city feed `from` changed from Oslo to Bogus City despite preceding selected value/history.
2. Page-version `true_from` changed from2025-03-01 to1900-01-01 while its candidate retains2025-03-01.
3. Candidate first `learned_at` changed to2099-01-01 in a2026-03-01 gathering build.

All three return **204 and change stored state**; expected422 and destination unchanged. Evidence `import-temporal.json/.txt`;31 assertions, six failed rejection/atomicity assertions. No tokens or full exports saved. `snapshot.py:171–198` excludes `from` from feed/history equality; build/version validation does not enforce version date against candidates; learned timestamps lack first-gathering consistency. These are one consolidated temporal-model validation finding with three independent repros.

## Completed checks

| Scope | Observed |
|---|---|
| Eight-epoch temporal/executive oracle | 590 checks pass: same-time offset snapshots, forward/backdated/empty/null/omitted versions, history/feed, D3-6, date boundaries and pagination |
| Hand-specified metadata/executive boundaries | 23 actual HTTP scenarios /391 checks pass: Effective override/invalid leap fallback/UTC date crossings; LF/CR/CRLF/U+2028; whole rendered299/300/500/501; title phrases, negation/ambiguity, executive-only contested |
| Sample epoch0 | 888 checks pass;129/129 candidates,81 correct selected fields,942 externally reconciled units,max80 |
| Sample epoch1 | 131/132 candidates,80/81 fields,942 units; sole coverage miss below, no received-evidence failure confirmed |
| 0/1/3 refusals | 211 checks pass: same-call spacing>=1s, required-wait union, charge reconciliation and candidate support; no browser-vendor sessions used, session cap N/A |
| HTTP load50 CPU2/memory3GiB | 275 checks pass across delay0/.9: max3.4199/4.1762s;129 sample candidates/81 fields;3982 aggregate external units each run,max80/build.20 concurrent refreshes produce one build and feed once |
|50 mixed reads/refreshes|19 checks pass, feed strictly ordered/exactly once and one coalesced build|
| Real accepted S1/S2/S3 upgrades |974 checks pass; same fixed S1 export refreshed twice yields identical27-entry feed and identical rendered page-content maps; S2 UTC Published fallback and S3 repeated roundtrip temporal answers pass|
| Same open browser S2→S3 |16 checks pass: token/key/original response and imported candidates/times retained; no repeated provider work|
| Cancellation/durability |40 checks pass: reset/import during repeated429 stops further retries; replacement state survives subsequent SIGKILL|
| Unanswered calls |13 checks pass: actual HTTP terminates failed62.6900s,36 external units,<=80; separate failed refresh62.1633s adds charges at as_of boundary without history/feed changes|
| Request clock / failed snapshot |44 checks pass; literal+ and percent-encoded equivalent offsets agree; clock advance during build does not change its request timestamp|
| UI / visual |176 behavior checks,333 layout checks (110 screen/state-width combinations),4 executive-only-contested simulated-response checks pass; changed screenshots inspected, details VISUAL.md|
| Harness |Stage1 122/122,stage2 12/12,stage3 9/9 pass. Slot free. Automatic later-stage probe not inspected|
| Sensitivity |Passing pure null-version control catches one retained-old-version fault on disposable code. Simulated budget flood passes80 units/15 renders. Unchanged provider reservation fault demonstration reused from S2-R3; provider module byte-identical. Old-CSS control detects prior one-column fault|
| Maintainability |Finite five-item sweep complete; F1/F2 remain blockers; one nonblocking RUN wording note, MAINTAINABILITY.md|

## Efficiency and coverage

Pinned A/B scripts were replayed against the candidate engine, then independently rescored against frozen corpus expectations (not the builder's support function). Epoch0: A951 units/129 candidates/81 correct fields, B942/129/81. Epoch1: A951/131/80, B942/131/80. No baseline correct outcome lost by B on this workload; no unsupported/wrong-metadata candidate. B local proxy is942/81=11.62963 units/correct field at epoch0,942/80=11.775 at epoch1. `efficiency-score.json` contains per-company results. D3-5 qualification applies to this comparison, not release approval while F1/F2 remain.

Both variants miss Brightwater's epoch1 funding page: it never appeared in observed search/research or render requests and spending reached80. This remains a discovery/coverage note, not a new mandatory received-evidence failure. Sample-tuned search wording and unknown other-corpus discovery behavior remain limitations.

Product's earlier26-versus27 feed observation is not independently explained: the fixed-input experiment produced27 twice with identical page contents and independent expected feed. This does not prove the cause of the earlier26 run; original source exports were not supplied for that comparison.

## Scope and remaining limits

Mock only; no live-provider validation or exhaustive temporal-import fuzzing. The bounded invalid temporal model cases are enough to BLOCK, not proof that other permutations are safe. Changed-provider candidate identity was not separately forced; ordinary repeated/absent/reappearing candidates were exercised. Ready S3 export roundtrips and reset/import durability are covered; separate in-flight S3 export and old-stage failed-export permutations were not executed. General unchanged auth/input-size controls retain earlier-stage/harness evidence; this review did not repeat every prior malformed-body case. The 50-build and50-mixed checks are measured, not a claim about arbitrary load.

Reviewer-only corrections and partial runs are retained in `REVIEWER-NOTES.md`; none is a product finding. No unresolved product failure beyond F1/F2 was confirmed. Reproduce those first on the next integrated SHA, then regress changed persistence/import behavior. Human submission artifacts remain outside this verdict.

## Closure

Ten owned containers and their network removed; clean candidate clone unchanged; harness slot free. Offline submission check after evidence staging reports only the four existing human artifacts: root README.md, FACTORY.md, room.json and dossier-runway.com.json. No evidence-caused check finding. See offline-before.txt, cleanup.txt and candidate-clean.txt. Review ended; later candidate revisions are unreviewed here.
