# BLOCK — S2-R3

Exact integrated candidate: **c9d4e62a74613d36da0574123bf80b8fc917fd10**. Reviewed from a clean clone. Container image: `sha256:698e870392cf684c545f522dfe3ef779ea513b7ef7e04575aeb0f560a64817fa`. Stage1 remains byte-identical to accepted `a20e6fafc265b91862675e2b3ca908c47de09d6e`.

## Confirmed mandatory finding V1

**Clause:** supplied S2-part2 visual brief, applies to every screen: two-column tablet layout, one column on phone. **Expected:** the main cards form two columns at tablet width. **Actual:** at 768 CSS pixels, `/login` and `/signup` each show both main cards stacked, each728px wide atx20. The six evidence field sections also remain a full-width single column. No horizontal overflow is required to reproduce this failure.

The breakpoint at `stage-2/app/web/static/styles.css:147–151` makes `.half` full-span and `.list` one-column through960px. Evidence sections use `card full` at `stage-2/app/web/static/js/screens/evidence.js:36`. This is a missed stated requirement, not a taste judgement.

**Reproduction:** run `ui_journey.py` against the unchanged container. Inspect `screens/login-768.png`, `signup-768.png`, `evidence-768.png` and `screens/tablet-layouts.json`; 1280/375 positive controls are alongside them. `VISUAL.md` records the complete brief review. This is the sole new confirmed mandatory finding in this review.

## Fix replays and current-candidate results

- `state_checks.py`:89 checks pass. Previous duplicate field/value/page import now rejects422 atomically. Wrong JSON field types2014.0 versus2014 andtrue versus1 reject; null-kind Kernel/Browserbase candidates reject. Valid export/rank controls, null-kind Nimble, one page with different values and retrieved-at/build-time controls pass. D2-5 requires candidates from the last ready build; imported S1 candidates use researched_at, so the new retrieved_at equality rule is consistent with the agreed contract. Failed/in-flight upgrade controls preserve the last ready timestamp.
- `load50.py`:244 checks pass on actual CPU2/memory3GiB container using the mock directly. Fifty distinct builds all terminate, max2.8779s atdelay0 and3.4666s atdelay0.9. Complete sample identities101/101,69 supported selected fields; aggregate3982 external units equals3982 stored spending in each run, max80/build.
- `ui_journey.py`:170 checks pass. All six screens/testids; no horizontal scroll at375/1280; local assets; latest-read wins for explicit reload and polling; lost create/refresh retry same body/key without duplicate build; refused/uncertain/failed/not-found/auth states. Building poll gaps1.4995–1.5000s. All six screenshots visually inspected. The automated behavior checks do not erase V1.
- Real acceptedS1 image upgrade:28 API checks,15 same-open-browser D2-9 checks and24 failed/in-flight state checks pass. Same token, same key/body and original response survive; no extra provider work on import/retry; D2-4 candidate derivation/reselection correct. Next successful build replaces imported candidates. No full export or tokens persisted.
- `cancel_rates.py`:38 checks pass. Reset and import during first429 wave prevent subsequent retries and stale writes; refused calls cost0.
- `unanswered_review.py`:actual unchanged service waits on unanswered HTTP requests, terminates failed62.6618s,36units =one25-unit research submission plus11lite searches. No call result is fabricated. External90s watchdog, at-least30s wait and<=80 checks pass. This is a slow connection-close test, not proof of every possible timeout/retry combination.
- `budget_probe.py`:independent simulated100-page provider flood finishes at80externally recorded/80charged units with15renders and15CEO candidates. After that positive control, one disposable fault replacing the reservation predicate withTrue spends335units/100renders; the same test fails as expected. Candidate untouched. This isolates accounting sensitivity; actual concurrency is covered by the container load.
- Harness: stage1 **122/122**, stage2 **12/12** pass (stage2 9.23s), output `checks/s2-verify-r3`. The automatic later-stage probe is not part of this review; no later-stage spec/log was read. Slot free.
- `MAINTAINABILITY.md`:finite structure/naming/duplication/dead-code/run-instructions inspection completed. No additional requirement blocker. Palette text pairs/monogram variants have contrast>=6.85 in `contrast.json`; this is a finite declared-palette check, not exhaustive browser accessibility certification.

## Reused unchanged evidence

Diff against withdrawnR1 is confined to `app/imported_fields.py`, `app/snapshot.py`, `tests/test_snapshot.py`; research and UI code are unchanged. The following R1 evidence is reused, not claimed rerun: `../9c1d2b831c4e205061a07732e5de401544003ad8/VERDICT.md` and its committed drivers/results (commitc6fda936241cfa63443234422b20f5532eebb254).

R1 epoch0:740checks,101/101candidates,69fields,942externalunits,max80. Rates:174checks,0/1/3refusals,>=1s same-call retry gaps and required-wait unionD2-8; adjusted times2.2318/0.2653/0.4216s. Inherited API/state:316checks. Controlled corpus:29scenarios/964checks,38candidates including all17selection-lab candidates, third-party browser-only support and whole rendered-text boundary controls. The import changes do not affect discovery, rendering, rates, selection or provider prices; import-specific checks were rerun here.

Epoch1 remains a retained coverage/quality note:103/104corpus candidates and68/69fields at942units. Brightwater funding page never appeared in observed search/research and budget reached80. This is not classified as a new mandatory received-evidence failure. Optional browser vendors are unused; their four-session bound is vacuous for this Nimble-render-only build, not vendor integration coverage.

## Independent efficiency replay

Pinned code6a8b1f00b6ba18a49173ad3d0542543971673d72; frozen sampleepoch0, fresh mock percompany, nofaults, prices from mock log,80limit. Replayed supplied script, then independently rescored complete outputs with the pre-implementation oracle (`score_efficiency.py`, `efficiency-independent.json`).

| Variant | Units | Correct candidates | Missing | Unsupported | Correct selected fields |
|---|---:|---:|---:|---:|---:|
| A baseline |942|88|13|0|62|
| B2 chosen |942|101|0|0|69|
| C nonqualifying |708|101|0|0|69|

B2's local proxy is942/69=13.65217units per correct selected field, or942/101=9.32673per correct candidate. C remains nonqualifying under lead's B2 decision: sample equivalence does not establish completeness for skipped browser-only pages. The three additional search phrasings were tuned on the sample corpus. Budget limits how many pages can be rendered; no universal corpus-completeness claim is made. Stage1's436/69 is historical, not this stage's baseline.

## Reviewer corrections and coverage limits

The initial50-build run through the audit proxy failed because its listener became the instrumentation bottleneck; attempted calls absent from its log made provider charging reconciliation incomplete. Raw `load50-proxy-inconclusive.*` retained. Direct mock rerun passes and is the reported load result.

UI attempts had a response-body/navigation race, premature uncertainty/poll assertions, and a Playwright string-eval blocked by CSP. Their raw files are retained; corrected public-locator/response waits yield170/170. None is a product finding. Initial unanswered-provider pricing matched a `research` substring, while actual research uses `/nimble/v2/agents/runs`; retained wire paths prove one25-unit submission. `unanswered-pricing-helper-error.json` retains the mistaken calculation, and `unanswered.json` contains the corrected36-unit reconciliation without rerunning or changing elapsed time.

Finite scope, not exhaustive proof: live providers, all vendor session APIs, every possible deadline/Retry-After combination and every accessibility/browser/device variation are unmeasured. Existing no-trade-off,<=80, adjusted<=10s and input/cancellation gates remain requirements. No product code edited. Review stops with this single BLOCK verdict; next candidate replays V1 at768 with375/1280 controls and regresses its changed UI rule.

## Closure

Six owned review containers and the owned network were removed. Clean candidate clone, no product edits, harness slot free. Offline checks before evidence commit and closure report only the four pending human submission artifacts: README.md, FACTORY.md, room.json, dossier-runway.com.json. No finding is caused by these verification artifacts. Review ended.
