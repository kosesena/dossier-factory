# R6 changed-code inspection and evidence reuse

Exact diff e6420afbf84d8d8462e99a1ef9796dc244e728f4..a20e6fafc265b91862675e2b3ca908c47de09d6e under stage-1 is pages.py only, +7/-1. Candidate clone clean before execution.

- Structure: pages.py:46 delegates the trailing-boundary predicate to :56–59. Existing support/cut ordering remains.
- Naming: `_ends_with_line_break` at :56 names the semantic question; its docstring relates it to A.1.
- Duplication: :59 uses Python splitlines, also used by `_leading_cut` at :66 and sentence parsing. No new list of line-ending characters can drift from the parser.
- Dead code: the helper is called by every snippet edge decision at :46; no unused path added.
- Running instructions: Dockerfile, RUN.md and process entry unchanged. Existing reproduction commands remain valid; new boundary/fault commands are recorded in commands.md. R1 broad readability sweep is reused, not repeated.

The helper adds a splitlines call on trailing whitespace only, replacing a literal LF-membership test. Provider scheduling, retries, budget guards, research reservations, HTTP/auth/state/idempotency/import/export and cancellation code are unchanged. R5's all-500 and 50-build CPU2/memory3GiB timing/load results, R2's product regressions and fixed A/B/D baseline are reused. They are not claimed as rerun on R6. R6 independently exercises real HTTP boundary recognition, existing D10/retry and P3/P5 cases, the sample and shipped harness. These cover the changed behavior and sample consumption. The broad load test is not repeated because this bounded string predicate introduces no requests, waits, concurrency or storage changes. This is a code-based judgement, not a new empirical R6 worst-case load measurement.

Residuals remain: no live-provider calls; unusual unmarked snippet cuts/mid-text joins under final D10; measured response over1.25s under heavy host load may lift the prompt rule. These were recorded in R5 and are not newly verified here.
