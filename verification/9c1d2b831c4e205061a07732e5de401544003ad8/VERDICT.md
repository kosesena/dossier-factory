# BLOCK — Stage 2, S2-R1 (withdrawn)

Candidate: **9c1d2b831c4e205061a07732e5de401544003ad8**. Reviewed from a clean detached clone, Docker image `s2-verify-r1` digest `sha256:6370922585178d51ae594580f64866d5a41c1fe1c0cdddfc0f16d3a53f255f74`. Stage-1 tree equals accepted `a20e6fafc265b91862675e2b3ca908c47de09d6e`. No product edits.

Lead withdrew this candidate after the confirmed import finding below. This is the single consolidated verdict; it is not a completed full-stage review. The already-running controlled corpus check finished without another finding. No new candidate check was started after withdrawal.

## S2-F1 — duplicate candidate identity accepted on import

**Clause:** inherited §10 requires invalid state to return `422 validation_failed` without replacing state; Stage-2 Candidates and D2-2 require one candidate per field/value/page URL.

**Reproduction:** `state_checks.py`. Seed a valid dossier export; replace its CEO field with a controlled, valid independently ranked model. Valid imports and independent selection controls pass. Duplicate one candidate, preserving the same value and URL, and recompute the field's selected flags, status, value and citations with the independent oracle. This isolates duplicate identity from inconsistent selection.

**Expected:** POST `/_test/import` returns 422 and a following export equals the original state.

**Observed:** returns **204**; subsequent export differs and retains the duplicate candidate. Both rejection and atomicity checks fail. `state.json` records the duplicated public field and HTTP status, without tokens or the full private export. `state.txt` records the checks. The helper uses real HTTP against the unchanged container.

**Cause inspected:** `stage-2/app/imported_fields.py:58`, `stage2_field`, validates each candidate and equality with the selection output, but never enforces unique `(value, url)` identities within a field. The pure selection function intentionally does not deduplicate.

Positive controls cover independent authority, recency/offset, missing-publication, URL, provider, string-value, equal-value, null-kind and empty selections. Invalid provider/kind/excerpt/date/selected-type/status/value/order controls reject atomically. These do not substitute for the still-unrun real Stage-1 upgrade check.

## Completed independent results

| Check | Result |
|---|---|
| Epoch 0 sample | 740 checks pass; 101/101 supported candidates, 69/69 selected fields, 942 external units, max80/build |
| Epoch 1 sample | 772 rows, one broader corpus coverage miss described below; 103/104 corpus candidates, 68/69 fields, 942 units |
| 0/1/3 consecutive 429 | 174 checks pass; same correct candidate model; retry gaps >=1s; external spend80 each |
| API/state inherited regression | 316 checks pass: input bounds/auth/idempotency/concurrent same-domain writes/50 mixed requests/export/import/reset and import cancellation |
| Import/selection targeted checks | 67 rows; two failures are the one S2-F1 finding; all other controls pass |
| Controlled corpus, already running at withdrawal | 29 company scenarios/964 checks pass; 38 candidates, including all17 selection-lab candidates, static/browser conflict, unsupported research claim's hidden cited page, third-party browser-only support, A.1 length/linebreak/ellipsis/header/negation/dedup controls |

Results contain wire arguments, returned browser texts, provider answer times, external mock costs and public dossier models. The provider proxy records no credential headers. Requests are confined to local mocks. Service had `--cpus 2 --memory 3g`; timing-sensitive runs were serialized by the reviewer. Product later disclosed a separate short local mock/process check during review; no timing failure is asserted here.

Required-wait measurements (D2-8; overlapping waits count once, discretionary excess is not excluded):

| Refusals | Raw wall | Required-wait union | Adjusted | Minimum retry gap |
|---|---:|---:|---:|---:|
| 0 | 2.2318s | 0 | 2.2318s | N/A |
| 1 | 3.2749s | 3.0096s | 0.2653s | 1.0390s |
| 3 | 7.5360s | 7.1144s | 0.4216s | 1.0259s |

All measured provider replies in these rate cases were <=1s. Optional browser-session providers were not used, so session-specific cap/expiry behavior is N/A to this implementation; Nimble rendered extract is permitted alone.

## Epoch 1 coverage note — not another mandatory finding

Brightwater funding `42500000` at `https://harbourdaily.test/2025/10/brightwater-labs-bets-on-low-energy-desalination-units` is in the full-corpus oracle but was not returned by any observed search or research call. Its browser text was not obtained. The build spent80 and returned funding unknown. The raw complete-corpus comparison correctly reports one miss; that comparison is broader than evidence actually returned in this build. Under §4's evidence boundary and §9's completion at budget, this observation establishes a coverage/quality loss, not a confirmed mandatory omission of received evidence. The fixed epoch0 comparison remains unchanged. Epoch1 is a fresh-build comparison here; in-place epoch refresh checks remain unfinished.

Chosen B2's independently measured epoch0 local proxy is **942/69 = 13.65217 units per correct selected field** (942/101 =9.32673 per correct candidate). The pinned A/B2/C experiment replay has not run in this review. Builder figures A942/88, B2942/101, C708/101 remain attributed builder evidence. C remains nonqualifying by lead's completeness decision; no new qualification is claimed.

## Limits and outstanding work

Withdrawal stopped the finite C01–C12 review. **Not run on this candidate:** stage2 harness;50 distinct builds at0/.9s; full timeout/endless-page/budget-fault diagnosis; real accepted-S1 upgrade including browser continuation; UI behavioral races and all-screen screenshots/visual inspection; independent pinned variant replay; new deliberate-fault sensitivity; completed once-per-stage maintainability sweep. Some code was inspected to diagnose F1 and prepare remaining checks, but that is not the completed sweep. These checks must resume on the next integrated candidate; builder results are not replacements.

Reviewer infrastructure corrections: initial internal Docker network did not expose host ports; it was replaced before checks with a local network and loopback-published ports, all provider URLs still explicitly local. The first state helper assumed sample Quillmate had a CEO and raised IndexError; the corrected helper supplies a valid controlled CEO field before mutation. `state-driver-initial.txt` preserves that reviewer error. Neither is a product finding. The prep epoch1 command error was already corrected before candidate testing and documented in the preparation record.

Builder fix `8011bc50deb789b54c4c89384f76ba3ab4db52e1` was received while closing; it has not been independently tested. It additionally reports retrieved_at/build-time consistency validation. Await the next full integrated SHA; replay S2-F1 first, then affected valid import/upgrade controls and the outstanding finite checks.

## Closure

Offline check before evidence commit reports only the four pre-existing pending human artifacts: `README.md`, `FACTORY.md`, `room.json`, `dossier-runway.com.json`. No evidence-created finding. The harness was never started; its slot is free. Owned service, audit proxy, mock containers and their network are removed at closure. Clean candidate clone and frozen Stage1 remain untouched.
