# BLOCK — S1-R3

Exact candidate: `839c45ec583f08dc181cbf43e1e04d75aa9bf555`.
Review scope: the changed retry rule and lead-requested regressions. This is a new verdict on this SHA only. R2's unchanged product checks, independent baseline replay and reservation checks are reused from `../0b7f3e665f7ba2bca630f4ee041d6d751f3b7d95/`; R1's broad maintainability sweep remains recorded at `../9ef5e42777591712367da9ba59a7cd1710ad55d6/`.

## Confirmed mandatory failure R3-F1: served search evidence discarded

**Clauses:** §4 evidence/support, §8 ready-build completeness; explicitly included by lead in S1-F4 and R3 replay. This is the continuing completeness issue, not a new release gate.

**Expected:** the successful targeted search serves `Evidence Lab CEO: Dana Ruiz.` for `https://evidence-lab.test/team`. The independent Appendix A oracle supports CEO `Dana Ruiz`. Even if extraction permanently refuses, the ready dossier must retain that known value with a citation to the served sentence; terminal time <=10 seconds.

**Observed, actual unchanged container + real WebRouter:** extraction returned HTTP429 four times. Build ended `ready` in **5.968010753 s**, CEO unknown (null, no citations), research funding known12000000, **32 units**, **48 units remaining**. Maximum provider response **0.956069875 s**. The provider log records the successful search serving the exact supporting sentence before the failed extracts. Positive control with extraction successful returns CEO Dana Ruiz with a supporting, served citation in6.293283044 s and33units. Neither missing evidence nor malformed support explains the loss.

**Cause observed in code:** `stage-1/app/research/providers.py:126–132` reduces successful search responses to URLs and drops snippet/body text; `build.py` only receives page text after extraction. The new retry wait at providers.py:219–222 does not change that loss.

**Reproduction and evidence:** `controlled_provider.py`, `controlled_http.py` (scenario `extract-refused`), `controlled-http-r3.json`, `controlled_support.py`, `controlled-support-r3.json`. The support check scores saved observed text; it does not use builder labels. Each scenario has an external30-second polling bound.

## Passing changed-rule and regression observations

| Check | Result |
|---|---|
| Real HTTP no-fault control at nominal0.95s | Both fields known,6.293283044s,33units |
| Real HTTP first429 per logical call at nominal0.95s | Both known,7.275295420s,33units |
| Real HTTP three429 per logical call at nominal0.95s | Both known,9.034881087s,33units; max actual reply0.953027458s |
| Real HTTP three429 at nominal1.0s | Both known,9.518101505s,33units; max actual reply1.007855s |
| F1 allHTTP500, nominal0.9s | Failed5.180209461s,zero spend;24requests,max actual reply0.901971709s |
| CPU2/mem3GiB50distinct builds,delay0 | Allready,max4.499002168s;69/69samplefields;3476externalunits=storedsum,max80/build |
| Same load,delay0.9 | Allready,max7.920229421s;69/69;3476units,max80/build |
| Shipped stage1 harness | 122passed,32.74s |
| Independent sample regression | 792checks pass;69/69correct supported fields;436units,max48/build |

The nominal1.0s test's measured responses slightly exceed1s because of scheduling/wire overhead. Its raw `each actual reply<=1s` condition is false; this is **test-condition classification, not a product failure**. It still finished under10s with complete fields. The0.95s case is the strict <=1s qualifying observation. No claim of exact-boundary coverage is made.

Load evidence is compacted from local `load50-r3.json` into committed `load50-summary-r3.json`: checks, per-domain timing, returned fields, aggregate price counts. Full verbose local log remains under run-4/verify/r3; it is not the only evidence. Request maxima0.177368583s/no-delay and0.017427333s/delayed; all50creates202 in each run. Corpus provenance, field support and per-call independent prices are retained in `sample-r3.json`.

Economy remains **436/69 =6.31884058 units per independently correct field**, a **local proxy**. The fixed baseline from R2 remains A720/69,B555/69,C436/69,D211/61 (D rejected for8lost fields). No baseline replay was needed because the workload/prices and baseline revision are unchanged. The mandatory completeness failure prevents this candidate from qualifying despite unchanged sample economy.

## Changed-risk sensitivity and code inspection

`retry_sensitivity.py` runs the unchanged candidate engine with an independent simulated provider at0.95s and3refusals, then a separate disposable process with just `QUICK_WAIT` changed from0.05 to1.05. The control passes8.900702379s/33units with both fields; the single-constant fault loses CEO at9.291160713s/32units. The control and fault results are committed; this demonstrates that the regression detects loss caused by retry pacing. No candidate file changes. R1 support/budget sensitivity and R2 reservation sensitivity are reused, since those guards did not change.

Finite changed-code inspection: structure remains one retry path (`providers.py:185–226`); `QUICK_WAIT` and `asked` have local meanings (`:45,:193`); no new duplicated path; no dead branch observed; run interface unchanged and research README lines27–34 documents waits. The claim that evidence is not lost to waiting does not address already-served search evidence (mandatory R3-F1 above). Broad readability sweep was already done in R1 and was not repeated.

## Conditions, limits and closure

Clean detached clone `run-4/verify/candidate-r3`, candidate image built from its stage-1 Dockerfile. Service containers used2vCPU/3GiB and PORT8081. Internal Docker network; NIMBLE_API_KEY=local and local mock base only. No live provider requests, no later-stage specifications opened. Harness automatically attempted its later-stage overshoot; only stage1 evidence was inspected and preserved. Full exports/tokens were not saved.

Tests do not prove arbitrary refusal combinations or real live-provider latency. Prior unchanged-rule evidence covers import/auth/idempotency/cancellation/body limits and budget boundary. No new broad API sweep. One confirmed product failure consolidated above. Candidate stayed unchanged. Offline check before evidence commit reports only pending human artifacts README.md,FACTORY.md,room.json,dossier-runway.com.json. Owned containers/network are removed at closure. Review ends with this BLOCK; next integrated candidate must replay served-search retention first and regress the changed evidence rule.
