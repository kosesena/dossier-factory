# PASS — S1-R6

Exact candidate: `a20e6fafc265b91862675e2b3ca908c47de09d6e`.

No unresolved mandatory failure was observed in this review under the supplied stage-1 specification, final D10 and accepted edge readings. The sole remaining R5 blocker is fixed. This PASS applies only to this SHA and the documented finite scope; it does not certify later product changes or completion of the four pending human submission artifacts.

The frozen plan is `plan.md`; reproduction commands and conditions are in `commands.md`. The candidate was checked from a clean detached clone and Dockerfile-built image. All actual service containers used2vCPU/3GiB, local providers on an internal network, and real WebRouter. No product source was edited. Independent tests ran serially before the harness.

## R5-F1 replay and boundary regression — PASS

Clauses: Appendix A.1, §4 served evidence, §8 completeness, final D10 line-break precedence. `linebreaks.py` exercises19 actual HTTP scenarios and247 check rows:

- For each LF, CR, CRLF and U+2028:299-character sentence+break; exactly300-total snippet ending in a break; final ellipsis+break; leading-ellipsis content sentence+break. All16 positive cases retain CEO Dana Ruiz with a1..500-character supporting excerpt served for that URL by Nimble.
- Exactly300 characters without a break, trailing spaces bringing the text to300 characters, and an ellipsis followed only by spaces are negative controls. All remain correctly excluded.
- The original failing299-character sentence+CR now returns CEO known in **2.168065292s**, **32 units**. Maximum scenario time **2.770831001s**; maximum actual provider response **0.056963709s**. All costs reconcile to the external provider log and remain<=80.

The full saved received snippets, configurations, dossier field/citations, response timings and charged attempts are in `linebreaks-r6.json`. No SDK transformation is inferred: these are actual HTTP/WebRouter outcomes. The prior R5 SDK witness and failure remain in the immutable R5 evidence directory.

## Existing D10 and served-text regressions — PASS

`controlled_http.py`:32 scenarios,416 check rows, all pass. Includes original R3 extraction-refusal evidence retention, R4 successful non-supporting extraction, unpunctuated lines,299/300/500-character line-ended sentences, earlier sentences through500,501 rejection, final D10 short unterminated tail positive, exact300 negative, mid-text ellipsis positives, attached/detached leading-first-content exclusions, line-break precedence, later-content preservation, and trailing standalone ellipsis behavior.

Actual timing controls (each measured provider reply<=1s): permanent extract429 **5.997395795s/32units**, successful extract **5.813974670s/33**, first refusal **4.991506169s/33**, three refusals **9.065884337s/33**. Both required fields and citation provenance remain correct; no timing/completeness trade-off is used.

`independent_texts.py`: six actual HTTP P3/P5 cases,82 check rows, all pass. Later supporting snippets for an already-seen URL survive both successful and failed extraction. Research citations absent from extracted prose remain usable; first-snippet and unextracted-research positive controls pass, and the header-only research negative remains excluded. Exact-domain search count and extraction deduplication remain correct. Evidence: `controlled-http-r6.json`, `independent-texts-r6.json`.

## Sample and shipped harness — PASS

- Independent12-company epoch0 sample: **792 check rows pass;69/69 independently correct supported fields;436 externally logged units;maximum48/build**. All citations pass the independent Appendix-A/provenance checks. Per-company units and values are saved in `sample-r6.json`.
- Stage-1 shipped harness: **122/122 passed in34.43s**, no failures/errors/skips. See `harness-stage-1.counts.json` and `harness-stage-1.log`. Only stage1 output was inspected/copied; the harness automatically attempted its later-stage overshoot, which was not reviewed.
- Total independent candidate checks this round: **1,537**, all pass. The deliberately broken sensitivity service is excluded from this count.

Comparison conditions remain fixed: sorted12-company sample,epoch0, fresh fixture/mock log per build, §9 prices, all charged attempts counted externally, independently derived supported-value sets (R1 static_text correction retained). **436/69 =6.31884058 units per correct field** is a local proxy. R2's independently replayed pinned baseline is reused: A720/69, B555/69, C436/69; D211/61 rejected for losing8 fields. No baseline/workload change. Current C retains all required sample outcomes and the remaining reviewed blocker is resolved.

A first sample launch raced service startup and attempted reset before listening, producing connection-refused before any build. The orchestration now waits for health; the unchanged ready service's complete rerun passes. Raw startup error is retained in `sample-output-startup-race.txt`, with classification in `review-notes.md`. This is a reviewer startup race, not a product failure.

## Sensitivity and maintainability

After the actual CR control passes, a separate disposable same-image service restores only the old LF-only `_ends_with_line_break` predicate in memory. The same CR input yields CEO unknown in2.963377459s at32units, and the independent value and citation checks both fail. `boundary_fault_service.py`, `boundary_fault.py`, `boundary-fault-r6.json` reproduce this single-behavior fault. Candidate source remains untouched. Previous support/budget/reservation/research sensitivities are reused where those rules are unchanged.

The only stage-1 diff is pages.py +7/-1. Structure/naming: line46 calls the descriptive helper at56–59. Duplication: splitlines matches A.1 and the leading-edge rule at66, avoiding a separate line-ending table. Dead-code check: the helper is used by the snippet path; no unused branch added. Running instructions and entry point are unchanged and commands.md supplies review reproduction. No new maintainability finding. See `inspection.md`; R1's once-per-stage broad sweep is retained.

## Reused evidence and limits

The new helper operates on trailing whitespace only. It changes no provider call, wait, scheduling, retry, budget/reservation, HTTP/auth/storage/idempotency/import/export or cancellation code. Accordingly, R5's all500 and50-build load checks and earlier unchanged product/state checks are reused, **not claimed as rerun on R6**. R5 measured all5004.5363s;50 builds under2CPU/3GiB max4.5636s(delay0)/7.8572s(delay0.9),69/69 sample fields,3476units reconciled,max80/build. R6's actual D10/retry/sample/harness checks exercise the changed predicate and guard against its direct effects. This is a code-based regression-scope judgement, not an empirical R6 worst-case load measurement.

Relevant immutable evidence: `verification/e6420afbf84d8d8462e99a1ef9796dc244e728f4/` for R5; `verification/0b7f3e665f7ba2bca630f4ee041d6d751f3b7d95/` for baseline and broad product replays; R1 verdict for the original finite plan/readability sweep. Earlier blockers are retained as history, not erased.

Production-only residuals remain recorded: unmarked live snippet cuts at other lengths or mid-text joins under final D10; measured response>1.25s under heavy host load can lift the prompt bound. Live30/120/300 behavior remains unmeasured because live use is prohibited. No claim covers every provider/host-load combination.

Review complete. All five owned containers and the internal network removed; candidate clone clean. Offline check before evidence commit and at closure reports only the four pending human artifacts: README.md, FACTORY.md, room.json, dossier-runway.com.json. Evidence adds no new submission-check finding. This PASS is for the exact stage-1 candidate, not those outstanding human deliverables.
