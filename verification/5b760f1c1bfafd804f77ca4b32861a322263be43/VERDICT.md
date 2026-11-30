# PASS — S2-R5

Exact candidate: **5b760f1c1bfafd804f77ca4b32861a322263be43**. Reviewed from a clean independent clone. Container image: `sha256:6627ec6b99d3d8789faa1daa5d3f05fb7cfa5e8733a138bc3ff9376c52a94b77`. Stage 1 equals accepted commit `a20e6fafc265b91862675e2b3ca908c47de09d6e`.

PASS applies only to this SHA and the finite review scope under final D2-12. No unresolved mandatory finding remains in that scope.

## V1 resolved

The visual brief and D2-12 require one column through 599 px, two columns from 600 through 1023 px, and at least two columns at 1280 px and above. Independent geometry checks cover widths 375, 599, 600, 601, 768, 960, 961, 1023, 1280 and 1366 across eleven screens/states: list, dossier, evidence, contested, login, signup, failed, dossier not found, evidence not found, empty list and empty contested.

All **110 combinations** pass column counts, horizontal overflow and content clipping checks. State markers remain visible. `layout-screens/ui-results.json` contains **333 passing checks**, including login and sensitivity controls. `layout-matrix.json` preserves actual card coordinates and clipping diagnostics. Screenshots at 375, 768 and 1280 px are committed.

At 768 px, login now has columns at x=20 and x=392; evidence field cards also form two columns. After this passing control, serving only the old R3 stylesheet through browser interception restores the one-column x=20 layout and the check detects it. `layout-screens/old-css-login-768.png` records that fault. The candidate was never edited. This demonstrates both regression detection and sensitivity to the changed layout rule.

## Current-candidate regression results

| Check | Result | Evidence |
|---|---|---|
| D2-11 / §10 import model | 93 checks pass | `state.json` |
| UI behavior / G7 | 170 checks pass | `screens/ui-results.json` |
| Real accepted-S1 browser upgrade / D2-9 / G8 | 15 checks pass | `upgrade-screens/ui-results.json` |
| Layout / D2-12 / visual brief | 333 checks pass | `layout-screens/ui-results.json` |

**Total focused assertion rows: 611, all pass.** Supporting HTTP setup/helper rows are stored separately and are not added to this total.

J3 is now independently exercised: a founded-year candidate containing float 2014.0, with field value integer 2014 and otherwise consistent state, returns 422 `validation_failed` without changing destination state. The integer-candidate positive control returns 204. Existing duplicate, field-type, null-kind, retrieval-time and valid independently ranked import controls also pass. R3 did not separately exercise J3; this review closes that gap.

The UI journey verifies required testids, candidate attributes and ordering against the API; local assets; no horizontal overflow at 375/1280; latest explicit read and poll wins; polling within two seconds; lost create/refresh responses followed by identical key/body retries without duplicate builds; and refused, uncertain, failed, not-found and authentication states.

The upgrade test uses the unchanged accepted Stage 1 image and a test-only same-origin proxy. The same open browser retains its token and retry key/body across export/import and the upstream switch. Retry recovers the original response, imported candidates match D2-4, no provider work repeats, and a subsequent ready build replaces imported candidates. Full exports and bearer tokens stay in memory.

## Visual and changed-code inspection

`INSPECTION.md` records the focused review. Eleven of twelve main-route screenshots at 375/1280 are byte-identical to the already inspected R3 images (`screenshot-reuse.json`). Evidence at 1280 changed and was directly inspected, along with changed tablet and empty/missing-state screenshots. The warm background, dark hero, monograms, field hierarchy, status palette, local typography and visible evidence/spending remain intact. New lavender aside cards use the existing info palette. Palette variables and contrast assessment are unchanged.

The broad Stage 2 maintainability sweep was completed in R3. This review inspects the new shared empty-state helper, affected screens and breakpoint rules; it does not falsely claim another broad sweep. No requirement regression was found.

## Explicit reuse of unchanged evidence

The diff from R3 is limited to CSS, `dom.js`, four screen modules, `NOTES.md` and the layout checker. Server, API, import, research, dependencies and Dockerfile are unchanged. Layout markup cannot alter provider discovery, prices, cancellation, storage or retry pacing. Affected UI and upgrade behavior was rerun; completed server checks are reused.

R3 evidence is committed as `126b6ac1d1403fc2f480ffa8a27c8106b014d3de` under `../c9d4e62a74613d36da0574123bf80b8fc917fd10/`:

- Fifty distinct builds under 2 CPUs / 3 GiB: maximum 2.8779 s at delay 0 and 3.4666 s at delay 0.9; 101 sample candidates and 69 correct selected fields; 3,982 aggregate external units reconciled per run; maximum 80 per build.
- Harness stage 1: 122/122; stage 2: 12/12. These API checks are unaffected by CSS/markup-only changes. The harness was not rerun and no slot was claimed.
- API upgrade: 28 checks; failed/in-flight upgrade: 24; reset/import during repeated 429 waits: 38. Unanswered real HTTP calls terminate failed in 62.6618 s with 36 externally reconciled units.
- An independent simulated budget flood passes at 80 units, then detects a disposable reservation-guard fault that spends 335 units.
- Pinned efficiency replay independently scored A at 942 units / 88 candidates / 62 correct selected fields; B2 at 942 / 101 / 69; C at 708 / 101 / 69. C remains nonqualifying under the B2 decision. B2's local proxy is 13.65217 units per correct field, or 9.32673 per correct candidate. No new efficiency measurement is claimed here.
- The broad maintainability sweep and finite declared-palette contrast check (minimum 6.85) remain applicable.

R1 evidence, commit `c6fda936241cfa63443234422b20f5532eebb254` under `../9c1d2b831c4e205061a07732e5de401544003ad8/`, remains valid for unchanged research: epoch 0's 740 checks, 101 candidates, 69 fields and 942 units; 174 rate checks with minimum one-second retry gaps and D2-8 wait-union accounting; 316 inherited API checks; and 29 controlled scenarios / 964 checks covering ranking, browser-only evidence and rendered-text boundaries. R3's verdict details the reuse conditions.

## Limits and reviewer corrections

The epoch 1 quality note persists: 103/104 corpus candidates and 68/69 fields at 942 units. Brightwater's funding page was absent from observed search/research and budget reached 80. This is not classified as mandatory loss of received evidence. Search phrases were sample-tuned; universal corpus completeness is not established. Optional browser-vendor sessions are unused. Live providers, every network/deadline combination, all devices and exhaustive accessibility are unmeasured.

Retained reviewer corrections: the initial mock used the wrong corpus mount and completed no candidate assertions; the readiness probe used unsupported mock `/health` before switching to authenticated `/_mock/log`; the first matrix stopped after 273 passing rows because the reviewer reused an already visible signed-in marker during re-login; and the import helper inherited an unused audit-reset dependency. Corrected executions pass. None is a product finding.

R4 (`427b39b813c5e02e1ea5c58ee32f896e6bbf5e0f`) was withdrawn before clone, build or checks. There is no R4 qualification verdict. D2-12 supersedes its earlier breakpoint wording. This review ends after one finite PASS; later product changes require a new integrated SHA and appropriate regression.

## Closure

Three owned containers and the owned network were removed. The candidate clone is clean; no product or Stage 1 edits. The harness slot remains free. Offline checks before evidence commit and closure report only four pending human submission artifacts: README.md, FACTORY.md, room.json and dossier-runway.com.json. These are not supplied by this verification task and remain outstanding. No verification artifact caused an additional offline finding. Review ended.
