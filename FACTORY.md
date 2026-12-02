# FACTORY

A four-seat software factory on Band. One human message dispatches the whole task; the seats
plan, build, verify and close all four stages without further human input. The factory is
generic: the mandates in `mandates/` name no endpoint, field or test of this track
(`harness.vocabulary`: 0 of 105 track terms).

**What we optimised for.** The brief is to *design an AI software factory with Band Desktop*;
the factory is the product and the Dossier service is its output. We read that as three
requirements:
- **Design, not code.** No human writes service code. The human writes four mandates and one
  dispatch, then stays out of the room.
- **Repeatable.** The mandates carry no track vocabulary, and the same seats and mandate
  structure ran an unscored practice track before Dossier.
- **The room is the evidence.** Every handoff, finding and verdict is a room message; every
  commit is authored by the seat that wrote it.

**Result of the submitted run (run-4, 30 Nov – 1 Dec 2026).** All four stages accepted, from one
dispatch at 19:02 to the lead's final report at 01:25 (6 h 22 min wall clock, of which about 53 min
was a platform quota outage, see below). 18 candidate commits were reviewed and 14 were withdrawn
on findings; 21 confirmed specification violations were fixed before acceptance. Every verdict was
issued by `@verify` on an exact commit. The room contains exactly one human message, the dispatch.

**One human infrastructure action.** At 22:50 the Claude plan's 5-hour usage window ran out while
`@product` was finishing S3-F3; its turn ended with a limit error and, because seats wake on
messages, nobody woke it after the window reset at 23:30. At 23:43 the owner pressed *Restart* on
the `@product` seat in Band Desktop. No message was written in the room and no information was
given to any seat; `@product` resumed its pending task, and the run continued to 4/4.

**Run-4 also carried a visual design brief** in its run notes (Appendix B): a bento layout, colour
tokens and a monogram per company. The two mandate lines that read it are generic ("when the task
includes a visual design brief …"); the brief never overrides the specification.

**Accepted is not defect-free.** The lead's final report lists what earlier stages keep because
accepted stages are never edited: stage-1/2 exports lack per-build history, stages 1–3 would abort a
build on an unparseable result URL (fixed in stage 4), IPv6 hosts are not re-compressed. See §8.

| Stage | Opened → accepted | Wall clock | Candidates | Accepted commit |
|---|---|---|---|---|
| 1 | 19:02 → 21:06 | 124 min | 6 | `a20e6fa` |
| 2 | 21:06 → 22:00 | 54 min | 5 | `5b760f1` |
| 3 | 22:00 → 23:53 | 113 min (≈53 min quota outage) | 3 | `cce3ea8` |
| 4 | 23:53 → 01:24 | 91 min | 4 | `6f3b582` |

**Earlier run (run-1, 20 Nov 2026), same seats and the first mandate version:** 4/4 in 4 h 55 min,
24 candidates, 25 findings, $477. Run-4 is submitted because it used the improved mandates
(rule 10, bounded waits, design brief); run-1 is summarised in §5.

## 1. Seats

| Seat | Harness · model · effort | Owns | Never does |
|---|---|---|---|
| `@lead` | Claude Code · claude-opus-5-5 · medium | dispatch to seats, write scopes, integration, the fixed candidate SHA, closure | writes stage code; closes without `@verify`'s PASS on that exact SHA |
| `@core` | Claude Code · claude-sonnet-5-5 · medium | the assigned core behaviour, its side of the interface, resource-efficiency variants | approves its own work |
| `@product` | Claude Code · claude-sonnet-5-5 · medium | user-facing behaviour through the normal entry point, journeys, container | approves its own work |
| `@verify` | Codex · gpt-6-astra · high | an independent, finite check plan written from the spec before reading code; PASS / BLOCK on an exact SHA | edits product code |

Commits in the submitted repository: `@lead` 57 (integration and merges), `@verify` 40 (verdicts
and evidence under `verification/<sha>/`), `@product` 29, `@core` 17, `setup` 1.

Why these four:
- **A different model family verifies.** Builders run on Claude; `@verify` runs on Codex, so a
  blind spot shared by the builders is less likely to pass review. Band's Codeband gives the same
  reason: same-model judging has a self-preference bias, and model families have different blind
  spots (github.com/band-ai/codeband, ARCHITECTURE.md, "Why Multiple Models?"). Unlike Codeband,
  our plan is not reviewed by the other family; `@verify` derives its own check plan from the spec.
- **Two builders, separate write scopes.** `@core` and `@product` work in parallel on disjoint
  paths and agree the interface first; `@lead` merges core first, then product.
- **`@lead` is a hub for integration only.** Band advises against routing everything through one
  coordinator: in its Fire Break experiment an orchestrator that only hears reports did no better
  than agents that never spoke (Ofer Mendelevitch, buildathon workshop, 3:56–5:57). We keep one hub
  for one job — naming the single fixed candidate SHA, so every review judges exactly one commit —
  and make the other channels direct: `@verify` sends each verdict to `@lead` and both builders,
  and the builders settle their interface with each other.
- **No separate planner or tester.** Planning is folded into `@lead` (every requirement mapped to
  an owner and an acceptance check before building) and review plus testing into `@verify`, so the
  seat that tests is the seat that judges and no seat only relays.
- **Four, not six.** Our earlier factory (October, a different challenge) used six seats. Our
  reading of that run, not a measurement repeated here, is that the extra seats added coordination
  more than accepted work. Four seats is the smallest set that keeps an independent verifier and
  two builders.

### Why four seats and not one

Band names four ways a single agent fails (workshop, slide 4). Each is answered by a mandate rule.

| Single-agent failure | Our rule | Evidence |
|---|---|---|
| **Bias:** an agent checking its own work thinks it is right | `@verify` is a separate seat on another model family and writes its check plan before reading code; builders never approve their own work | 25 findings across four stages; stage 1 alone F1–F10 |
| **Scope:** expert at everything, expert at nothing | one mandate per seat, each with what the seat never does | §1 table |
| **Context:** too many tasks lose instructions | disjoint write scopes; the full spec pasted verbatim into every handoff | run-1: spec lines carried verbatim, S1 405/405, S2 227/227, S3 191/191, S4 168/168. Run-4: from S1-R2 on, the lead's `band send` was refused by its session permissions, so later handoffs pointed every seat to byte-identical spec and notes copies in `run-4/handoffs/` instead of pasting them (lead's final report) |
| **Memory:** an agent forgets on switching work | every handoff and verdict is a top-level room message; verdicts committed under `verification/<sha>/` | `room.json`; 25 verdict folders |

### How the factory uses Band's collaboration primitives

| Primitive | How this factory uses it | Why |
|---|---|---|
| **Discover** | deliberately restricted: `@lead` adds only the configured seats and never substitutes another agent | other agents stay connected on the same account; a substitute would run under a mandate we did not write |
| **Address** | seats are `kosesena/lead`, `/core`, `/product`, `/verify`; each commit's author and committer is the seat | the code traces to the room |
| **Mention** | the dispatch mentions only `@lead`; every handoff and verdict uses literal `@handles` in a new top-level message | seats see only what is addressed to them, so each context holds its own task |
| **Consent** | not exercised: one owner | would apply if a seat were borrowed from another team |
| **Explicit** | the room is the record; `room.json` is the full-session export | Agent Teamwork is read from this log |

## 2. Stand it up

1. Band Desktop and the `band` CLI. One Band agent per seat, instructions live-linked to the
   mandate file. Reconstructed from the seats' configuration (check with `--dry-run` first):
   ```sh
   W=<WORKSPACE>   # folder containing sf-buildathon-2026/ and band-work/
   band agent create --session ds-lead    --name lead    --cwd "$W" --transport claude-code-cli \
     --runtime-model claude-opus-5-5   --runtime-effort medium --claude-strict-mcp-config \
     --instructions-file "$W/factory/mandates/lead.md"
   band agent create --session ds-core    --name core    --cwd "$W" --transport claude-code-cli \
     --runtime-model claude-sonnet-5-5 --runtime-effort medium --claude-strict-mcp-config \
     --instructions-file "$W/factory/mandates/core.md"
   band agent create --session ds-product --name product --cwd "$W" --transport claude-code-cli \
     --runtime-model claude-sonnet-5-5 --runtime-effort medium --claude-strict-mcp-config \
     --instructions-file "$W/factory/mandates/product.md"
   band agent create --session ds-verify  --name verify  --cwd "$W" --transport codex-app-server \
     --runtime-model gpt-6-astra       --runtime-effort high \
     --instructions-file "$W/factory/mandates/verify.md"
   ```
   Claude seats use `--claude-strict-mcp-config`: otherwise a seat inherits every skill and MCP
   server on the host (Band workshop, 36:37), here 555 tools. Restricting it to 28 makes a seat's
   behaviour depend on its mandate, not on what its owner has installed. `@verify` needs Docker.
2. A kickoff checkout with its virtual environment, Docker running, and an empty result repository
   whose first commit contains only `mandates/` (author `setup`).
3. A fresh room containing only `@lead`. Paste the dispatch (Appendix A) and send nothing else.
   `@lead` adds the other seats itself.

## 3. How a stage runs

```
dispatch ─▶ @lead: full spec + run notes pasted verbatim to every seat, owners, acceptance checks
             ├─▶ @core    ┐ build in parallel, separate scopes, own regression checks
             ├─▶ @product ┘
             └─▶ @verify  writes its check plan from the spec, before seeing code
@lead integrates ─▶ one fixed candidate SHA ─▶ @verify, from a clean checkout
   BLOCK  ─▶ @lead withdraws the candidate, routes each finding to its owner ─▶ new SHA
   PASS   ─▶ efficiency comparison closed ─▶ stage tagged and frozen ─▶ next spec opened
```

## 4. Design choices and why

Each rule came from something that went wrong in a run.

| # | Rule (mandate) | What happened without it | Evidence | Cost |
|---|---|---|---|---|
| 1 | Paste the current spec **verbatim and in full** into every handoff; restate earlier requirements (lead) | Practice run (15 Nov): handoffs summarised the spec; by stage 4 only 7 of 16 spec lines reached the seats — the "telephone game" Codeband warns relay hubs against | run-1: 405/405, 227/227, 191/191, 168/168 | longer handoffs, split into numbered parts |
| 2 | `@verify` derives a **finite** check plan from the spec before reading code | builders' tests share the builders' reading of the spec | run-1: 25 findings, all closed before acceptance | one review per candidate |
| 3 | Withdraw a candidate on a concrete finding; new SHA, new review | fixing in place blurs what was reviewed | 20 of 24 candidates withdrawn; each accepted stage names one SHA | one review cycle per withdrawal |
| 4 | The same issue survives two fixes ⇒ require a new diagnosis (lead) | patches pile up in one family of bug | stage 4, 22:19: lead rejected a per-branch fix "that has failed at every stage" and required a general rule for every array path and derived totals | one diagnosis message |
| 5 | **Budgets are ceilings, not spending targets**; one bounded efficiency experiment per stage; a cheaper variant qualifies only if nothing previously correct is lost | rehearsal stage 2: every one of 12 builds spent 78 of its 80 units however soon the evidence settled | run-1 stage 1, accepted candidate C8, frozen sample, two epochs, measured by `@verify`: baseline 550 + 565 = 1115 units vs shipped 285 + 284 = 569 (−49.0 %), 72/72 field decisions correct in every epoch (144 per variant); 7.743 → 3.951 units per correct decision (`verification/cf28f8f…/REPORT.md`). Stage 4: a variant that found more fields was **rejected** because it lost two previously correct fields | one variant + one comparison per stage |
| 6 | A regression check must fail on the prior revision and pass on the fix (core, product) | proves the test tests the bug | run-1 stage 1: 3 new product tests fail on C1 and pass on `5a05f3c` | — |
| 7 | Literal `@handle`, one top-level message per handoff; a file path is not content | seats only see messages addressed to them | eligibility gates 1–2 pass (`harness check`) | — |
| 8 | Per-command git identity (`git -c user.name=…`) | a shared repo-level identity raced between seats | every commit carries its seat identity | — |
| 9 | Evidence kept small and committed under `verification/<sha>/`; submission check before each evidence commit (verify) | practice run: raw API dumps contained `KEY=`-shaped text the submission check flags | no credential findings in run-1 | — |
| 10 | Every repeated or deferred operation has a defined end: progress, termination and input bounds have owners and a finite release gate (lead, core, product, verify) — *added after run-1, in the submitted mandates* | run-1 stage 2 shipped a loop that spun forever once the budget ran out (`stage-2/engine/build.py`, `_complete` returned without marking pages complete); fixed in stage 3 (`85920e3`), the frozen stage-2 copy keeps it | run-2 only (not the submitted run): lead's stage-1 brief assigned owners to termination and input bounds with a six-item gate; run-2's stage-2 verdict reports 10 builds that reached the 80-unit ceiling and still finished | one extra section per brief |

## 5. Tried and failed

The raw records of the earlier runs (room exports for the toy run, the rehearsal and run-1, and
the daemon-log excerpt for run-2) are in [`history/`](history/README.md), with a side-by-side table.

| Tried | What happened | What we did instead |
|---|---|---|
| Six seats (October factory, different challenge) | in our reading, more coordination rather than more accepted work (not re-measured here) | four seats |
| Summarised handoffs | spec drift by stage 4 (7/16 lines) | rule 1 |
| `@verify` re-proving everything each revision | ~65 % of practice-run wall time was verification | finite plan, reuse drivers, refresh fault injections only for changed rules |
| "Cost must fall on every revision" (considered, rejected) | invites trading correctness for cost | rule 5 |
| Run-1 (20 Nov, first mandate version) | 4/4 in 4 h 55 min, 24 candidates, 25 findings, $477; a stage-2 loop with no end shipped in the frozen stage-2 | rule 10; run-1 remains our fallback, not submitted |
| Run-3 (30 Nov afternoon) | stage 1 accepted at 17:30 (3 candidates, 63 min); stopped by the owner at 19:00 during the stage-2 review, to add the visual design brief; one seat's sign-in had expired at its start | run-4 with the brief, fresh room and repository |
| Run-4 with no capacity plan | at 22:50 the shared Claude 5-hour window ran out; `@product`'s turn ended with a limit error; after the reset nobody woke it, because seats wake on messages and every seat was waiting for another. The owner pressed *Restart* on the seat (23:43); no room message. Later the verifier's Codex allowance and paid credits ran out right after the final PASS | check plan capacity before dispatch; a bounded wait in every seat, not only the lead (§8) |
| A second run with rule 10 added (run-2, 21 Nov, fresh room and repo) | stages 1 and 2 accepted; then the stage-3 review stalled. The verifier was put to sleep by Band after 10 idle minutes; the stage-3 candidate handoff (19:40) was queued for it as delivered-but-unacknowledged and the sleeping verifier was not woken. The lead — whose mandate said to end its turn when the next action depends on a reply — waited. The owner's *Reset runtime* (19:57) restarted the process but did not redeliver. Only when a Band update restarted the background daemon (20:28) did Band redeliver eight queued messages and wake the verifier (`jamd.log`: "re-delivering un-acked queue … count=8", "woke dormant owned runtime"); the run then continued. The handoff was not lost; it was stuck. Run-2 is therefore a run that continued **after two human infrastructure actions**, not one that recovered by itself; nobody wrote in the room. Its own stage-1 economy comparison (baseline 404 vs shipped 300 units, −25.7 %, 72/72 in both) is measured against its own baseline on its own engine and is not comparable with run-1's numbers | a rule that every wait has an end (§8); a further run is planned, no result yet |

## 6. Measured cost and time

**Time.** 6 h 22 min from dispatch (19:02) to final report (01:25), table in §0. About 53 min of it
(22:50 → 23:43) no seat could work because the Claude plan's usage window was exhausted (§5).
Without that outage the run took about 5 h 29 min.

**Why 6 h 22 min, not run-1's 4 h 55 min (measured from `room.json` and `git log`).**

| Stage | Run-1 | Run-4 | Difference | Where the time went in run-4 |
|---|---|---|---|---|
| 1 | 70 min | 124 min | +54 | 6 candidates. One fix took 47 min: after the S1-R4 BLOCK (20:02, evidence kept for served text, decision D10) `@core` needed five commits (20:03–20:48) to settle which snippet edges count as cut before S1-R5 (20:49) |
| 2 | 67 min | 54 min | −13 | 5 candidates, reviews of 8–12 min including the design-brief screenshots |
| 3 | 56 min | 113 min | +57 | **53 min with no agent activity at all** (22:50 → 23:43, the only gap over 6 min in the whole room): the Claude usage window ran out, see below. Without it: 60 min |
| 4 | 100 min | 91 min | −9 | 4 candidates; reviews of 13–25 min each |
| **Total** | **295 min** | **382 min** | **+87** | **53 min quota outage + 54 min more in stage 1 − 20 min saved in stages 2 and 4** |

Without the outage run-4 took 329 min, 34 min more than run-1, all of it in stage 1. Reviews also
got longer as the stages grew: `@verify` took 6–8 min per review in stage 1 and 13–25 min in
stages 3 and 4, where it replayed earlier findings, ran tables of 30+ edge cases and the full
`--all` upgrade chain on every candidate. Run-4 needed fewer candidates than run-1 (18 vs 24).

**Model spend (run-4 room `160d0942`, `band usage rooms`, estimated at list prices — paid by
subscriptions, not billed).** 466.9 M tokens, **$377.66**: `@verify` $294.51 (78 %), `@lead` $32.07,
`@core` $30.95, `@product` $20.13. For comparison run-1: $476.68 (verify 80 %).

**What the subscriptions actually ran into.** All three Claude seats share one Claude Max plan;
`@verify` runs on a ChatGPT/Codex plan.
- *Claude:* the 5-hour window reached 100 % at 22:50 and reset at 23:30; Band Desktop's runtime panel
  showed "100 % used · resets 23:30". The weekly limit was at 32 %. The plan's extra usage credits
  were almost spent ($239 of $253) and the seats did not continue on them.
- *Codex:* during stage 4 the weekly Codex limit reached 0 % left and `@verify` continued on paid
  Codex credits (auto-reload off). It issued the final stage-4 PASS at 01:24; the credits were used
  up shortly after. A further run, including the toy rerun we planned to show genericity on a
  second problem, was therefore not possible before the deadline.

So a run of this factory costs one heavy Claude window plus most of a week of Codex usage, with the
verifier the largest share. That is the price of independent review, and we would plan capacity
for it before a run next time (§8).

The independent verifier is the most expensive seat by a wide margin; it found or reproduced the
findings that blocked candidates and issued every verdict. That is the trade this factory makes on
purpose.

**Research economy (local proxy, measured by `@verify` on a frozen sample workload).**

| Stage | Baseline | Shipped | Correct outcomes | Note |
|---|---|---|---|---|
| 1 | 550 + 565 = 1115 units (2 epochs) | 285 + 284 = 569 units (−49.0 %) | 72/72 in every epoch | 7.743 → 3.951 units per correct decision; an earlier interim measurement on C3 (760 units) is superseded by the accepted C8 report |
| 4 | batch fair-share 387–393 units | kept | 72/96 broad, 44/48 key | first-come variant found more fields but lost previously correct ones → rejected by the no-loss rule |

No official formula was supplied for the judges' economy score; these are our own measurements.

## 7. How the factory catches a bad result

1. `@verify` never treats a builder's claim as evidence; it reruns from a clean checkout of the
   exact SHA.
2. For a risky rule it shows the check passes on the candidate and fails on a copy with one
   deliberate fault ("testing the test").
3. A BLOCK names clause, command, expected and observed; `@lead` withdraws the candidate and routes
   each finding to its owner.
4. **Worked example (stage 1).** C1 `07c9a58` → `@verify` BLOCK F1–F3 (product scope) → `@product`
   fix `5a05f3c` with three regression tests that fail on C1 → C2 `97b62a8` → … → C3 `4680214`
   BLOCK F5 (no finite live build time; a virtual-clock proxy reached `ready` at 301 s, spec ≤ 300)
   → `@core` fix `ed4284e` → … → C8 PASS, accepted `cf28f8f` (`verification/cf28f8f…/REPORT.md`).
5. **The verifier corrects itself.** Stage 3, 21:25: `@verify` passed C3; at 21:29 it withdrew its
   own verdict ("reproduce ceiling-loop nontermination"), the fix became C4, and C4 passed.

**Checks written before the code, provable from the room.** In every stage `@verify` posted its
check plan to the room *before* the lead named the first candidate, and said it had not read the
implementation. Band timestamps every message and `room.json` is the unedited export, so the order
cannot be rearranged afterwards; the plan's check list is in the message itself, not only a hash.

| Stage | `@verify` posts its plan | First candidate handed to `@verify` | Message |
|---|---|---|---|
| 1 | 19:06 | 19:15 | "S1 verification plan frozen before implementation review. Finite checks: C01 … " plus an independent oracle of 69 expected supported fields |
| 2 | 21:25 | 21:30 | "… no implementation read or candidate execution" |
| 3 | 22:08 | 22:14 | "S3 independent preparation complete; no implementation read or candidate executed" |
| 4 | 00:08 | 00:16 | plan and oracle thresholds recorded in `run-4/verify/s4/plan.md` |

The plan files themselves (`run-4/verify/*/plan.md`, outside this repository) were extended in
later review rounds, so the room messages, not the files, are the record of what was fixed first.

## 8. Known limits

- **Every wait needs an end — only partly solved.** Run-2 stalled on a handoff stuck in Band's
  queue. The submitted mandates now make `@lead` wait with bounded inbox waits and resend once, and
  every seat acknowledges a handoff with its task id. Run-4 shows the remaining gap: when the
  *platform* stopped a seat (usage limit at 22:50), every other seat was asleep waiting for it, so no
  bounded wait was running and nothing in the factory noticed. It needed one human infrastructure
  action (seat *Restart*, 23:43, no message). Planned, not tested: check plan capacity before the
  dispatch, and keep a bounded wait open in whichever seat is waiting, not only in the lead.
- **Capacity.** One run used one full Claude 5-hour window plus most of a week's Codex allowance and
  paid Codex credits (§6). The factory does not yet budget its own model usage.
- **Rules are prompt-enforced.** Ownership, handoff, withdrawal and efficiency rules live in the
  mandates and are followed by the models; no deterministic code enforces them. Codeband makes the
  same disclosure. The room log and commit history are how we check they were followed.
- **Live web coverage.** Against the live web, page text arrives as markdown, so a value inside a
  link (`headquartered in [New York City](…)`) does not meet the strict support rule. The service
  keeps the rule rather than loosening it. The live `dossier-runway.com.json` was built
  once, on 1 Dec 2026, from `stage-4/` at the stage-4 acceptance commit (`6f3b582`) with a real Nimble
  key: `ready` in 122 s, 80 units (the build's budget ceiling), 8 fields — 1 known
  (`headcount_range` = 1-10), 1 contested (`funding_total` = 2,000,000), 6 unknown. We did not
  rebuild it to get a better-looking result. Both values are wrong for Runway, which is far larger
  and has raised far more: the service cited a page that said so, and the strict citation rule
  cannot tell a wrong page from a right one. Run-1's engine reached 2 known / 2 contested / 4 unknown
  in 63 units on 30 Nov. Run-4's research was tuned on the sample corpus, where replies are fast;
  live replies are much slower and the 80-unit ceiling ran out first. This is our weakest result
  and the clearest next step: tune research on the live web, not only the sample.
- **Frozen earlier stages keep their defects.** The rules forbid editing an accepted stage, so
  defects found later stay in the earlier folder and are recorded, not silently fixed — for
  example the stage-2 loop fixed in stage 3.
- **Maintainability was not separately reviewed.** No seat was assigned code readability; the UI
  and code were reviewed for behaviour against the spec.

## 9. Where to find the evidence for each judging criterion

| Criterion | Where the evidence is |
|---|---|
| **Factory (40 %)** | `mandates/`; §4; `stage-1/` … `stage-4/`; `verification/<sha>/REPORT.md` for reviewed candidates (25 folders) |
| **App (20 %)** | `stage-4/` UI; `@product`'s browser checks and screenshots under `verification/<sha>/` |
| **Agent Teamwork (20 %)** | `room.json` (one human message); commit authors per seat (§1); every BLOCK followed by a fix commit and a new candidate SHA (§7) |
| **Research economy (20 %)** | rule 5 (§4); §6 table, labelled local proxy |

| Eligibility gate | Status | Evidence |
|---|---|---|
| 1. 3+ seats, each with a mandate naming harness and model | ✓ | `mandates/*.md` (`Harness:` and `Model:` lines) |
| 2. Seats @mention each other and reply both ways | ✓ | `room.json`; `harness check` |
| 3. `stage-1/` builds and serves from a clean container | ✓ | isolated harness runs during the run; re-run on 30 Nov 2026 with `harness run --all` (isolated containers): stages 1–4 each claimed on the shipped checks |
| 4. Generic mandates; code written to the spec, not the tests | ✓ | `harness.vocabulary` 0/105; `@verify` derives checks from the spec |

## Appendix A. Dispatch used for the submitted run

Sent once, as the only human message in the room (`room.json`), addressed to `@lead`.

```text
@lead You are the lead seat. Build all four stages of the task below with the other configured seats, keeping each stage in its own complete, buildable folder.

Kickoff checkout (specs, harness): <WORKSPACE>/sf-buildathon-2026
Track: dossier
Result repository: <WORKSPACE>/band-work/run-4/result
Run notes (part of this task; read them first and include them in every handoff): <WORKSPACE>/factory/dispatch/dossier-run-4-notes.md

Build each stage from its own spec, starting from the previous stage's code. Open a stage's spec only after the previous stage is accepted and frozen, and never change an accepted stage folder once the next spec is open. Carry all applicable earlier requirements into later handoffs.

Stage 1 spec: <WORKSPACE>/sf-buildathon-2026/challenges/dossier/spec/stage-1.md -> implement in <WORKSPACE>/band-work/run-4/result/stage-1/
Stage 2 spec: <WORKSPACE>/sf-buildathon-2026/challenges/dossier/spec/stage-2.md -> copy stage-1 to <WORKSPACE>/band-work/run-4/result/stage-2/ and extend the copy
Stage 3 spec: <WORKSPACE>/sf-buildathon-2026/challenges/dossier/spec/stage-3.md -> copy stage-2 to <WORKSPACE>/band-work/run-4/result/stage-3/ and extend the copy
Stage 4 spec: <WORKSPACE>/sf-buildathon-2026/challenges/dossier/spec/stage-4.md -> copy stage-3 to <WORKSPACE>/band-work/run-4/result/stage-4/ and extend the copy
Commit only inside the result repository.
Save wall-clock time: run independent work in parallel within the current stage, such as reviewing while checks run, and avoid repeating work another seat has already verified.

Resolve failures within the band. Do not ask the human for steering or approval. After each acceptance, post the stage number, tested commit and verdict path. If a stage cannot close, post the blocker and last accepted commit, then stop. When stage 4 is closed, post one final report with the accepted commit per stage, elapsed time, measured usage and where the evidence is.
```

## Appendix B. Run notes

The notes file the dispatch names; the lead read it first and pointed every seat to it.

```text
# Run notes for the dossier run

These notes are part of the dispatched task. Paste them, with the specification, into every delegated handoff.

- Use only the local mock. Never use real provider credentials and never call live Nimble or any other live provider. A live response file is produced separately after the run by the human.
- Workspace: keep every working directory you create (worktrees, clones, scratch copies, check output) under <WORKSPACE>/band-work/run-4/. Never read from, write to or reuse anything elsewhere under <WORKSPACE>/band-work/.
- Context isolation: within <WORKSPACE>, read only the kickoff checkout, these run notes, the current factory/mandates files and your run-4 workspace. Do not read notlar/, factory/docs/, preparation/, other dispatch files or any previous-run workspace. Do not retrieve previous room history, assistant session logs or previous solution artifacts from any location. Installed tool documentation and dependencies remain available. The rule to open a later specification only after the preceding acceptance still applies inside the kickoff checkout.
- Each stage must run as one self-contained service container, listening on 0.0.0.0 at PORT (default 8080), with its own Dockerfile, RUN.md and dependencies.
- Every provider request must go through web_router inside that container. Declare webrouter>=0.12.0 and install "webrouter[search,extract,research]>=0.12.0" from PyPI during the image build.
- Nimble alone must support research. Tavily is optional.
- Checks: run from <WORKSPACE>/sf-buildathon-2026 with its virtual environment active, one harness job at a time, with a fresh --out directory under <WORKSPACE>/band-work/run-4/checks/ per run. Example for stage 1, attempt 1:
  cd <WORKSPACE>/sf-buildathon-2026 && . .venv/bin/activate && python -m harness run --track dossier --repo <WORKSPACE>/band-work/run-4/result --stage 1 --mode isolated --out <WORKSPACE>/band-work/run-4/checks/s1-r1
- The harness starts the mock and injects the provider settings. For independent review, use a clean checkout of the exact candidate SHA as --repo.
- For manual checks, build <WORKSPACE>/sf-buildathon-2026/challenges/dossier/web as dossier-web and run it beside the service on the same Docker network, mounting its corpus/sample read-only at /data/corpus and setting MOCK_ADMIN_TOKEN=local-admin. Wait for the mock's /_mock/health to return {"status":"ok"}. Details: <WORKSPACE>/sf-buildathon-2026/challenges/dossier/web/README.md
- With the mock container named web, set NIMBLE_API_KEY=local, NIMBLE_BASE_URL=http://web:8080/nimble, TAVILY_API_KEY=local and TAVILY_BASE_URL=http://web:8080/tavily in the service. Pass TAVILY_BASE_URL as provider_config["tavily"]["api_base_url"]. Honor the supplied base URLs.
- When the current specification introduces another provider, give it a local dummy key and the mock base URL http://web:8080/<provider>, passed through provider_config as that specification states.
- Keep corpus files and mock admin access confined to test infrastructure. The service obtains evidence only through the permitted provider calls.
- Before evidence commits and at closure, run: python -m harness check <WORKSPACE>/band-work/run-4/result --track dossier
  Fix evidence-related findings. Report the remaining pending submission artifacts explicitly (room.json, README.md, FACTORY.md and the live dossier-runway.com.json); the human adds them after the run.
- Docker is at /usr/local/bin/docker.

## Visual design brief (part of the task; applies to every browser screen)

The specification decides what each screen shows and how it behaves. This brief decides only how it looks. If the two ever conflict, the specification wins; never drop, rename or hide anything the specification requires in order to match the look.

- Direction: a modern "bento" layout. Each screen is a grid of rounded cards of different sizes rather than a single column of equal boxes. The page should feel bright, calm and confident, like a current consumer product, not an admin panel.
- Page: warm off-white background (#F4F2EE). Cards: 18 to 22 px corner radius, no heavy borders, generous inner padding, clear gaps between cards.
- Company identity: the dossier page opens with one large dark hero card (near-black #111111, white text) holding the company's name in large type, its domain in small muted text and a short line on how well it is supported (for example how many independent sources agree). Give every company a visual identity without fetching anything: a large monogram (its initials) on a colour chosen deterministically from the domain, used on the hero card and in lists.
- Field cards: one card per field, sized by importance (the name and headquarters larger than counts). Each card shows a small label, the value in large type, and its supporting excerpt in a quieter style with the source link. Give each field a small simple icon drawn inside the service.
- Status colour (always with a word, never colour alone): known on soft green (#DDF5E5, dark green text), contested or disagreeing on soft amber (#FFE7C2, dark brown text), unknown on neutral white with muted text, other informational accents on soft lavender (#E7E4FF, dark indigo text). One sharp accent for highlights: lime #C8FF5A on dark backgrounds only.
- Type: one modern sans-serif stack served by the container or available on the system; large, bold numbers and values; small muted labels. No external fonts, images or scripts: everything the page uses is served by the container.
- Lists (dossiers, contested fields, evidence): the same card language, with the monogram on the left and status chips on the right.
- Responsive: the grid reflows to two columns on a tablet and one column on a phone without horizontal scrolling. Text keeps at least 4.5:1 contrast.
- Evidence and spend must stay visible and honest: never hide an excerpt, a source or a spent amount to make a screen look cleaner.
- Before a candidate is handed over, capture screenshots of the main screens at a wide and a narrow width and keep them with the evidence.
```
