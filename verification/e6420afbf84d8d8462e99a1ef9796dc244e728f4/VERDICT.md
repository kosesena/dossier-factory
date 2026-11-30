# BLOCK — S1-R5

Exact candidate: `e6420afbf84d8d8462e99a1ef9796dc244e728f4`.

Independent review followed the frozen R5 plan and final D10, including lead's accepted first-content-sentence treatment for a detached leading ellipsis. Previous product/auth/import/idempotency/cancellation/body-limit coverage and fixed baseline comparison are reused from R2; R1's once-per-stage broad maintainability sweep is retained. This verdict applies only to this SHA.

## Confirmed mandatory finding R5-F1: CR line boundary lost

**Clauses:** Appendix A.1 line splitting, §4 evidence, §8 ready-build completeness, final D10 line-boundary precedence.

**Condition:** a successful targeted search serves a299-character whole supporting sentence for `https://evidence-lab.test/team`, followed by a carriage return (`\r`, U+000D). The received snippet is exactly300 characters. The sentence says Evidence Lab CEO Dana Ruiz, with lowercase filler that introduces no competing formatted value. Extraction permanently refuses with429. A carriage return is a line break under the same A.1 line splitting used by the independent oracle and the implementation's sentence parser; final D10 requires line boundaries to be checked before cut inference.

**Expected:** known CEO Dana Ruiz with a citation to that served sentence. **Actual:** CEO unknown, dossier ready in **2.177954584 s**, **32 units**, maximum provider response **0.055645750 s**. The LF-positive case with the same299-character sentence (also300 total) passes; the CRLF-positive case passes in2.179226585 s at32units. The exactly300-character snippet without any line break is correctly excluded under D10. Thus this is neither unsupported text nor an intended ambiguous-tail exclusion.

**Cause:** `stage-1/app/research/pages.py:46` checks only `"\n"` in trailing whitespace. It fails to recognize the received CR and applies the exactly300 cut rule at:47–48. `sdk-linebreak-r5.json` confirms real WebRouter preserves all300 characters including the finalCR. No SDK stripping or truncation explains the failure.

**Evidence/reproduction:** `controlled_provider.py`, `linebreaks.py`, `linebreaks-r5.json`, `sdk_linebreak.py`, `sdk-linebreak-r5.json`. The provider is local, the service container is unchanged, and every provider request goes through real WebRouter. The2-equivalent-input extension was recorded and sent to lead before execution, prompted by the changed code's LF-only check; it is existing A.1/D10 boundary coverage, not a new gate. Every scenario has a30-second terminal watchdog. Both raw failing rows concern the one missing field/citation and are consolidated into this single finding.

## Previously failing cases now pass

The32-case controlled set passes416 checks, with independently supported values, exact served citations, provider/URL checks, and externally reconciled spend. It includes:

- Original R3-F1, permanent extract429 after a supporting search: CEO known with its served citation; cold first build6.457985337 s,32units.
- Successful-extract control5.819615461 s; first4294.951979669 s; three4299.098964130 s. All are33units and all measured provider replies<=1s.
- R4-F1 successful non-supporting extract: search evidence retained.
- R4-F2 unpunctuated explicit LF ending and299/300/500-character whole sentences plusLF: retained. Earlier whole sentences through500 retained,501 excluded.
- Final D10 refinement: short unterminated tail now positive, exact300/no-boundary negative, mid-text dots/Unicode ellipsis positive, attached/detached leading-edge negatives, leading ellipsis on its own line does not suppress the next line, leading content followed by a line break retained, trailing standalone ellipsis leaves the preceding terminated sentence intact, and later sentences after an excluded first content sentence retained.

These results use final R5 interpretations. R4's historical negative expectation for the short unterminated tail is not silently rewritten.

## Newly approved P3/P5 controls

`independent_texts.py` passes82 checks across6 actual HTTP/WebRouter cases:

| Scenario | Result | Time / units |
|---|---|---|
| P3 later supporting snippet for previously extracted same URL, non-supporting successful extract | CEO Dana Ruiz retained |0.403726416 s /33 |
| P3 later supporting snippet for already-seen URL, extraction permanently refuses | CEO retained |2.156135293 s /32 |
| P3 first-encounter supporting snippet positive control | CEO retained |0.403324917 s /32 |
| P5 research citation for same extracted URL absent from extracted prose | funding12000000 retained |0.407281709 s /33 |
| P5 unextracted research URL positive control | funding12000000 retained |0.395337417 s /33 |
| P5 citation found only in extracted page header negative | funding unknown |0.398861417 s /33 |

The same-URL cases prove distinct served texts remain usable rather than merely changing the URL. Successful exact-domain search count remains one and extraction stays deduplicated. Values/citations are independently checked against all successfully served text, with external §9 cost reconciliation. See `independent-texts-r5.json`.

## Requested regression results

| Check | Result |
|---|---|
| F1 allHTTP500, first build on fresh service | failed4.536339710 s,0units;24responses,max0.906363125 s |
| 50 distinct builds,2vCPU/3GiB,delay0 | allready,max4.563636543 s;69/69 sample fields;3476units externally reconciled,max80/build |
| Same50build load,delay0.9 | allready,max7.857172920 s;69/69fields;3476units,max80/build |
| Independent12company sample |792checks pass;69/69 correct supported fields;436units,max48/build |
| Shipped stage1 harness | 122 passed, 1 warning in 33.52s |

Maximum create-request durations0.542580125s/no-delay and0.014988792s/delayed; all50create responses202 in each load. Timing-sensitive checks, then load, then sample, then harness were serialized; R4's overlapping-workload outliers were not repeated as an uncontrolled comparison. Load summary preserves check rows, per-domain timing/values and cost distribution; full verbose local log is supplemental only.

Economy remains **436/69 =6.31884058 units per independently correct field**, a **local proxy**. Fixed baseline A720/69,B555/69,C436/69,D211/61 remains as independently replayed in R2; D loses8fields and is rejected. No comparison workload/prices changed and no baseline replay was needed. This candidate still cannot qualify while R5-F1 remains mandatory.

## Changed-rule sensitivity and code inspection

P5 first passes on the unchanged candidate. A separate disposable same-image service then replaces only `Evidence._header_only` with the obsolete extracted-prose confirmation requirement. P5 loses funding (null instead of12000000), at33units, and both independent value/citation checks fail. Scripts `research_fault_service.py` and `research_fault.py`; result `research-fault-r5.json`. This refreshes sensitivity for the changed research-evidence rule without editing candidate source. Existing snippet/support/budget/reservation guard sensitivity from prior reviews is reused where unchanged. The deliberate fault is not a candidate failure.

Finite changed-code inspection:

- Structure: `build.py:137–153` now separates immediate snippet ingestion from URL-deduplicated extraction; the underlying R4-F1 cause is removed.
- Naming: `build.py:49–53` documents `_pages` and `_read`; `providers.py:50–58` names measured-pacing constants. Their scope and purpose are understandable.
- Duplication: `build.py:64–73` shares the support gate and caches each URL/excerpt judgment once; no parallel support parser added.
- Dead code: no new unused path observed in `pages.py:38–64` or `providers.py:80–107`. The boundary logic at pages.py:46 is the mandatory defect above.
- Running/behavior documentation: research README now describes independent texts, cut-edge handling and startup/pace rules; Docker/HTTP entry remains unchanged. The broad R1 readability sweep was not repeated.

Startup initialization now precedes per-call timing (`providers.py:135–136`), while the overall build start remains before it; warmup stays per-event-loop (`:85–107`). The1.25s measured threshold and1s pace cap are retained as authorized by lead. Observed cold first-build, retry and50-build cases pass; no assertion is made about every host-load pattern.

## Conditions, limits and closure

Clean detached clone `run-4/verify/candidate-r5`, Dockerfile-built image,Python3.12/webrouter0.17.0,2vCPU/3GiB per service,PORT8081. Internal Docker network with local mock/dummy key only. No real provider calls or later-stage specifications. Harness's automatic overshoot may run but only stage1 log/counts are inspected and preserved. No full account exports/tokens saved.

Production-only limitations recorded by lead/core: unmarked live snippet cuts at lengths other than300 or mid-text ellipsis joins may carry fragment risk under the final D10 rule; a measured reply over1.25s under heavy load lifts the prompt bound. Neither was demonstrated as a separate failure here. Live30/120/300 timing is not empirically validated because live provider use is prohibited. Unchanged product coverage and fixed baseline are reused, not falsely described as rerun.

One confirmed mandatory failure is consolidated above. Review ends BLOCK; next integrated SHA should replay the CR/LF/CRLF invariant first and regress its changed boundary rule. Owned containers/network are removed, clean clone unchanged. Offline check before evidence commit and at closure reports only pending human README.md,FACTORY.md,room.json,dossier-runway.com.json.
