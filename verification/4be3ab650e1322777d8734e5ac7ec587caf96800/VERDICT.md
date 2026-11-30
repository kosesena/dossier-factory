# BLOCK — S1-R4

Exact candidate: `4be3ab650e1322777d8734e5ac7ec587caf96800`.

Scope: the changed search-evidence rule, D10(a)/(b)/(c), and lead-requested regressions. Candidate source stayed unchanged in a clean detached clone. Reuse the unchanged product checks and pinned A/B/C/D comparison from R2 (`../0b7f3e665f7ba2bca630f4ee041d6d751f3b7d95/`), plus R1's broad maintainability sweep. This verdict applies only to this SHA.

## R4-F1 — successful extraction suppresses independent search evidence

**Clauses:** §4 served evidence, §8 ready-build completeness, D10(c).

The local provider successfully serves `Evidence Lab CEO: Dana Ruiz.` as the targeted search result for `https://evidence-lab.test/team`. A successful extract of the same URL serves only `Company information unavailable.`. Expected: CEO Dana Ruiz remains known with a citation to the search's supporting sentence, URL and provider. Actual: **CEO unknown**, ready in **0.426904833 s**, **33 units**. Research funding remains known. The independent Appendix A oracle verifies the search sentence before execution; it contains no negation or competing CEO value.

Cause: `stage-1/app/research/build.py:124–127` adds search text only in the extract-empty branch. A successful extract does not erase earlier served evidence under D10(c).

Reproduction: `controlled_provider.py` + `controlled_http.py`, scenario `successful-nonsupport-extract`. Evidence: `controlled-http-r4.json`, including both exact served texts and the returned dossier. Successful extraction of the same supporting sentence is the positive control (CEO known, valid served citation,5.846639670 s). The original permanent-extract429 case now preserves the supporting search citation.

## R4-F2 — explicit final line boundaries discarded by snippet filter

**Clauses:** Appendix A.1, §4 evidence/excerpt limits, §8 completeness, D10(a)/(b).

Expected: an explicitly ended served line is a whole sentence even without punctuation; certainly-whole sentences of1..500 characters remain usable. Actual when extraction permanently refuses:

| Served search text | Expected CEO | Actual CEO | Build time / spend |
|---|---|---|---|
| `Evidence Lab CEO: Dana Ruiz` followed by explicit newline | Dana Ruiz | unknown | 2.181932001 s /32 |
| Whole punctuated299-character sentence followed by newline | Dana Ruiz | unknown | 2.179182001 s /32 |
| Whole punctuated300-character sentence followed by newline | Dana Ruiz | unknown | 2.181903209 s /32 |
| Whole punctuated500-character sentence followed by newline | Dana Ruiz | unknown | 2.151739959 s /32 |

The length fixtures use the same supported CEO statement plus lowercase filler, with no extra formatted CEO name. Their exact bytes and expected values are in the driver and raw evidence. The299-character sentence plus newline totals300 characters; this demonstrates the threshold is applied to the whole snippet rather than whether its final sentence has an explicit boundary.

Cause: `stage-1/app/research/pages.py:41–43` drops the final sentence whenever snippet length>=300 or the text does not end in punctuation, without preserving the known trailing-linebreak boundary. Independent real WebRouter witness `sdk-text-r4.json` shows the full500-character sentence plus trailing newline arrives intact as501-character `.content`; loss is not attributable to SDK stripping. Repro witness script `sdk_witness.py` is run immediately after that configured fixture.

**Positive and negative controls:** the same unpunctuated sentence followed by a subsequent line passes; earlier whole sentences at299,300,301,499 and500 characters pass with supporting served citations. A501-character sentence is excluded. An ambiguous unterminated tail, an ellipsis snippet and a header are excluded as D10 permits. An ellipsis snippet followed by a successful full extract of the supported sentence yields the correct known field. These controls distinguish the confirmed explicit-boundary loss from permitted ambiguous-tail filtering.

Repro: `controlled_http.py` scenarios `unpunctuated-explicit-final-newline` and `explicit-final-newline-{299,300,500}`. Each real service test is externally bounded at30 seconds. These and R4-F1 are the two consolidated mandatory failures; both belong to the existing evidence completeness rule, not new release gates.

## Regression results and timing classification

| Check | Observed |
|---|---|
| Original R3-F1, permanent extract429, isolated fresh service | CEO known with valid served citation;6.336805086 s;32 units |
| Successful-extract control at0.95 s nominal reply delay | CEO known;5.846639670 s;33 units |
| First429 at0.95 s | CEO known;5.067778002 s;33 units |
| Three429 at0.95 s | CEO known;9.035302129 s;33 units |
| F1 all500, isolated fresh service | failed4.141453502 s;0 units;24 provider responses,max0.903999375 s |
| 50 distinct builds,2vCPU/3GiB,delay0 | All ready,max5.131824752 s;69/69 sample fields;3476 units externally reconciled,max80/build |
| Same load,delay0.9 | All ready,max8.410521045 s;69/69 fields;3476 units,max80/build |
| Stage1 harness | 122 passed in33.51 s |
| Independent sample corpus | 792 checks pass;69/69 correct supported fields;436 units,max48/build |

**Initial timing outliers are retained:** the first permanent-extract429 case took10.581489338 s and the initial all500 run11.489068671 s while load/harness/other review workloads were running. Provider-server reply measurements were<=1 s, but end-to-end receipt/scheduling under shared-host contention was not measured. After all other review workloads finished, fresh owned service instances passed6.3368/4.1415 s. These initial observations are inconclusive for the isolated timing contract, not silently discarded and not classified as additional confirmed product failures. `controlled-http-r4.json` retains the initial row; `controlled-isolated-r4.json` the recheck. `slow-http-overlap-r4.json` retains the initial all500 result; `slow-http-r4.json` the recheck. This does not prove arbitrary host-contention performance.

Load request maxima0.194583333 s/no-delay and0.016603792 s/delay0.9, all50 create responses202. `load50-summary-r4.json` preserves the checks, per-domain times/fields, aggregate cost and price counts; verbose raw load log remains in run-4/verify/r4. There is no dependency on that verbose log for the verdict.

## Sensitivity, economy and changed-code inspection

New fallback sensitivity: `snippet_sensitivity.py` uses an independent simulated provider where extraction permanently refuses. Candidate control preserves both expected fields in0.071595 s at32 units. A separate disposable process changes only `Evidence.add_snippet` to a no-op: CEO becomes unknown at32 units and the same check detects it. Files `snippet-control-r4.json` and `snippet-fault-r4.json`. Candidate source is never modified. Unchanged budget/reservation/support sensitivity from R1/R2 is reused.

Independent sample remains **436 units /69 correct fields =6.31884058 units per independently correct field**, with792 checks passed and max48 units/build. Scoring is recorded in `sample-r4.json`: every asserted citation is checked against served prose and the independent Appendix A oracle, with per-call prices reconciled externally. The fixed baseline remains A720/69,B555/69,C436/69,D211/61; D is rejected for8 lost fields. Units per correct field is a local proxy, not an official score. Mandatory R4-F1/R4-F2 prevent qualification regardless of sample economy.

Finite changed-code inspection: providers.py:126–135 now returns URL/content pairs; build.py:56–65 reuses the support gate for snippets; pages.py:37–46 contains the snippet-boundary policy. Structure remains small and shared support parsing is not duplicated. Names are understandable and no newly dead code was observed. Research README describes the fallback but also documents the restrictive behavior that fails D10; Docker/run interface remains unchanged. No broad readability sweep repeated. Additional combinations of repeated URLs across distinct query snippets were not independently tested in this finite review.

## Environment and closure

Clean clone `run-4/verify/candidate-r4`; image built from its stage-1 Dockerfile, Python3.12/webrouter0.17.0. Containers2vCPU/3GiB,PORT8081, internal network and local dummy keys/mock only. No live requests or later-stage specifications. Harness automatically attempted the later-stage overshoot; only stage1 evidence was inspected and preserved. No full exports/tokens saved. Unchanged auth/import/idempotency/reset/body-limit coverage is reused from R2 rather than rerun.

Offline check before evidence commit and at closure reports only the four pending human artifacts README.md,FACTORY.md,room.json,dossier-runway.com.json. Owned review containers/network are removed and clone remains clean. This review ends with BLOCK. On a new integrated SHA replay both D10 failures first, then bounded regression of the changed rule.
