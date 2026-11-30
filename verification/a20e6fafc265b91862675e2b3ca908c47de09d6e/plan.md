# Finite S1-R6 plan

Candidate a20e6fafc265b91862675e2b3ca908c47de09d6e. Frozen before implementation inspection/execution. Full spec, final D10 with first-content leading-ellipsis reading and line-boundary precedence; existing G1–G5 unchanged.

1. First actualHTTP/WebRouter replay R5-F1. For each LF,CR,CRLF,U+2028:299-character sentence+break; exact300-total snippet ending in break; ellipsis last sentence+break; leading-ellipsis content sentence+break. Expected CEOknown,1..500char exactserved support/correctURL/provider. Controls: exact300withoutbreak and trailing-spaces-only edges excluded. Budget<=80 externally reconciled,terminal<=10s,30s watchdog percase.
2. Replay existing32 D10/retry cases under FINAL interpretations and six P3/P5 cases, including research header negative. Reuse independent oracle, not builder expectations. Run serialized apart from load/harness.
3. On a passing boundary case demonstrate sensitivity using a separate disposable service with only the line-ending predicate restored to LF-only; expected CRfalse negative detected. Do not edit candidate source.
4. Sample12companies epoch0 sorted:69correct supported fields,436externalunits expected;harnessstage1 out checks/s1-verify-r6. Reuse fixed baselineA/B/D and unchanged broad product checks. Inspect exactdiff before deciding whether R5 timing/load evidence can be reused; state judgement and limits in verdict.
5. Inspect changed pages.py for structure/naming/duplication/deadcode/runinstructions (R1 broad sweep retained). Stop after these checks and one exactSHA verdict, or record results and end if withdrawn. Offlinecheck before evidence commit/closure; clean up owned resources. No live providers/later-stage specs/product edits.
