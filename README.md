# Dossier factory

**Band Dark Factory Buildathon 2026 · track: Dossier · team: Sena Köse (solo)**

**Video (2 min):** https://youtu.be/DPDxufutGKg · **Presentation:** https://claude.ai/artifact/WmKV8t6zyRiHLZNPSRToZ7

This repository was written by four AI seats working together in one Band room. A human wrote the
four mandates in `mandates/` and sent one dispatch; no human wrote service code and nothing else
was said in the room. The seats built the Dossier service through all four stages: a web research
service that keeps a company profile where every value cites the page excerpt that supports it.

| Seat | Model | Role |
|---|---|---|
| `@lead` | Claude Opus | splits the work, integrates, names the one commit under review, closes the stage |
| `@core` | Claude Sonnet | research engine and resource economy |
| `@product` | Claude Sonnet | API, browser screens, container |
| `@verify` | Codex (a different model family, to lower the risk of a blind spot shared with the builders) | writes its own checks from the spec before reading code; PASS or BLOCK on an exact commit |

## What sets this factory apart

One dispatch and no steering is the rule of the event, so it is our baseline, not our claim. What
this factory adds on top of it, each point with the file that proves it:

1. **The reviewer is a different model family from the builders.** Three Claude seats build;
   `@verify` runs on Codex. An agent checking work from its own model family tends to share its
   blind spots, so the seat that decides PASS or BLOCK never shares a model with the seats that
   wrote the code. → seat table above; `mandates/verify.md`.
2. **The checks exist before the code does.** In every stage `@verify` posted its check plan,
   written from the spec alone, before the first candidate commit existed: 19:06 before 19:15,
   21:25 before 21:30, 22:08 before 22:14, 00:08 before 00:16. The builders could not shape the
   code to the checks. → `room.json` timestamps; `FACTORY.md` §7.
3. **Green tests were not enough to pass.** The very first candidate passed all 122 checks shipped
   with the track and was still blocked, because it imported a founding year of 1700. Over the run
   the review found **21 specification violations**; **14 of 18 candidates** were withdrawn on a
   finding and fixed before any stage was accepted. Every candidate has its own folder:
   `VERDICT.md` for the 15 that were reviewed to a verdict, `WITHDRAWN.md` for the 3 the builders
   pulled first. → `verification/<sha>/`.
4. **The screens were checked like the API.** The app follows a written design brief, and the
   verifier checked it as strictly as the service: 333 layout checks over 110 screen, state and
   width combinations in one stage-3 review. → `verification/b6aafe5…/VERDICT.md`; `docs/screens/`.
5. **Every rule comes from a measured failure, and the failures are published.** Six runs of the
   same factory, from a 33-minute toy run to the submitted run, each turned a measured failure
   into a mandate rule (full spec in every handoff, budgets as ceilings, every loop needs an end,
   every wait needs an end). The raw room exports of the earlier runs are in the repository, so
   each comparison can be checked. → `history/README.md`; `FACTORY.md` §5.
6. **The failures of this run are written down, not hidden.** The 53-minute quota outage, the one
   seat restart, the weak live-web dossier and the cost are all reported with their evidence below.

## For judges: each rubric line, the measured value, and where to check it

| Rubric line | Measured | Where to check |
|---|---|---|
| **Factory (40 %)** | 4 of 4 stages accepted by the factory's own verifier; the kickoff harness `--all --mode isolated` claims stage 4 (`docs/checks/harness-all-summary.json`). Mandates are generic: no endpoint, field or test of this track. 21 spec violations found and fixed before acceptance. 6 h 22 min, $378 at list prices | `FACTORY.md` §0, §4, §6; `mandates/`; `verification/<sha>/` for all 18 candidates (15 `VERDICT.md`, 3 `WITHDRAWN.md`); tags `s1-accepted` … `s4-accepted` |
| **Agent teamwork (20 %)** | **1** human message (the dispatch) among 7,116 room events. 4 seats on 2 model families. Commits: lead 30 (merges), product 31, core 25, verify 17. 18 candidates, 14 withdrawn on a finding | `room.json`; `git log --format=%an \| sort \| uniq -c`; `FACTORY.md` §0 (the one infrastructure action, a seat restart after a quota outage, no message) |
| **Independent review** | In every stage `@verify` posted its check plan **before** the first candidate existed: 19:06 → 19:15, 21:25 → 21:30, 22:08 → 22:14, 00:08 → 00:16. On the first candidate all 122 shipped checks were green and it was still blocked (a founding year of 1700 was imported) | `room.json` timestamps; `FACTORY.md` §7 |
| **Research economy (20 %)** | 9.90 units per correct field on the stage-4 sample workload (12 companies × 2 epochs, 1,832 units, 185 correct fields); a cheaper variant (1,490 units) was rejected because it could not show nothing correct was lost | `evidence/s4-core-efficiency/`; `FACTORY.md` §6. A local proxy, not the official score |
| **App (20 %)** | Built to a visual design brief (bento cards, a monogram per company, status always in words). The verifier ran 333 layout checks over 110 screen/state-width combinations in one stage-3 review | `docs/screens/` (screenshots taken by `@product` at stage 4); `verification/b6aafe5…/VERDICT.md`; `stage-4/RUN.md` |
| **Live web** | `dossier-runway.com.json`, built once from `stage-4/`: 1 known, 1 contested, 6 unknown, 80 units. Our weakest result; both values are wrong for Runway | `FACTORY.md` §8 |

## Result of this run

- **All four stages accepted** in 6 h 22 min from one dispatch (30 Nov 2026 19:02 → 1 Dec 01:25),
  about 53 min of which was a platform quota outage (timeline below).
- **21 specification violations** found by the independent review and fixed before acceptance;
  14 of 18 candidate commits were withdrawn on findings.
- **One human infrastructure action, no human message.** At 22:50 the shared Claude plan's 5-hour
  usage window ran out and `@product`'s turn ended with a limit error. After the reset nobody woke
  it, because every seat was waiting for another. At 23:43 the owner pressed *Restart* on that seat;
  nothing was written in the room. Details in `FACTORY.md` §0, §5 and §8.
- **Capacity ran out at the end, too.** `@verify` finished stage 4 on paid Codex credits after the
  weekly Codex allowance was used up; the credits ran out right after the final PASS, so the planned
  toy rerun on a second problem was not possible before the deadline.
- **A visual design brief** in the run notes gave the screens a bento layout; two generic mandate
  lines make the builders follow such a brief and the verifier check it, never over the spec.
- **Model spend:** about $378 at list prices for the whole room (paid by subscriptions, not billed);
  78 % of it is the independent verifier, which issued every verdict.

## The 53 minutes: what happened, from `room.json`

All times are 30 Nov 2026, Europe/Istanbul (UTC+3), read from the room export. The three Claude
seats (`@lead`, `@core`, `@product`) share one Claude plan; `@verify` runs on a separate Codex plan.

| Time | Event in the room |
|---|---|
| 22:42:58 | `@verify` confirms a new stage-3 finding (F3: an import with an unknown field returns 500 instead of 422) on candidate `39d972c` |
| 22:43:00 | `@lead`, `@core` and `@product` each post the same error: *"You've hit your monthly spend limit … your 5-hour limit resets 11:30pm (Europe/Istanbul)"* |
| 22:43–22:49 | `@verify`, on its own plan, keeps working: the harness passes stages 1–3, then at 22:49:04 it posts **BLOCK** for `39d972c` with the evidence commit |
| 22:49:27 | `@lead` gets one more turn, accepts the BLOCK and assigns the fix (task S3-F3) to `@product` |
| 22:50:03–22:50:08 | `@product` starts the fix; its turn ends twice with the same limit error. **This is the last event for 53 minutes** |
| 22:50 → 23:43 | **0 events in the room.** `@verify` had nothing to review; `@lead` and `@core` were waiting for `@product`'s fix; `@product` was stopped by the limit |
| 23:30 | The Claude plan's 5-hour window resets. Nothing happens: Band seats wake on a new message, and every seat was waiting for another, so no message came |
| 23:43 | The owner presses *Restart* on the `@product` seat in Band Desktop. **No message is written in the room** and no information is given to any seat |
| 23:43:45 | `@product` resumes S3-F3 exactly where it stopped |
| 23:45:41 | `@product` reports the fix (`d2e17ec`) to `@lead` and `@verify` |
| 23:46:13 | `@lead` integrates it and opens review round S3-R3 on `cce3ea8` |
| 23:53:03 | `@verify` posts **PASS** for `cce3ea8` (1,256 checks); stage 3 is accepted and frozen at 23:53 |

**What it cost:** 53 minutes of wall time with no seat working (22:50 → 23:43). After the reset at
23:30, 13 of those minutes were lost only because nothing woke the stopped seat. The work itself
was not lost: `@product` continued its pending task after the restart and reported the fix two
minutes later.

**Why it happened:** we started the run without checking how much of the shared 5-hour window was
left. The mandates had bounded waits for slow replies, but no rule for a seat that the platform
stops. **What we would change:** check capacity before the dispatch, and give the waiting seats a
bounded wait that re-pings the stopped seat once its window resets (see "What we learned" below).

## How to read this repository

| Path | What it is |
|---|---|
| `FACTORY.md` | the factory: seats, how to stand it up, design choices and why, what failed, cost and time, how bad work is caught |
| `mandates/` | one file per seat; generic — no endpoint, field or test of this track |
| `room.json` | the full room, exported from Band; the only human message is the dispatch |
| `stage-1/` … `stage-4/` | one complete, buildable service per stage; each later stage started as a copy of the accepted earlier one |
| `verification/<sha>/` | `@verify`'s plan, evidence and `REPORT.md` for every reviewed candidate; tags `stage-N-accepted` point at the PASS |
| `docs/` | screenshots of the stage-4 app taken by `@product` during the run, and the harness summary; copied here by the human after the run |
| `history/` | raw records of the earlier runs (toy, rehearsal, run-1 room exports; run-2 daemon-log excerpt) and a side-by-side table, so the run comparisons in `FACTORY.md` can be checked |
| `dossier-runway.com.json` | `GET /dossiers/runway.com` from the highest accepted stage, built once against the live web on 1 Dec 2026 (see `FACTORY.md` §8) |

Every commit's author is the seat that wrote it (`git log --format='%an' | sort | uniq -c`).

## Run the service

```sh
cd stage-4
docker build -t dossier-stage4 .
export NIMBLE_API_KEY=...            # your own key; never commit it
export NIMBLE_BASE_URL=...           # the real Nimble endpoint (see stage-4/RUN.md)
docker run --rm -p 8080:8080 -e PORT=8080 -e NIMBLE_API_KEY -e NIMBLE_BASE_URL dossier-stage4
curl http://localhost:8080/health      # {"status": "ok"}
```

Then open `http://localhost:8080/` to sign up and request a dossier. Optional providers and the
full list of screens are in `stage-4/RUN.md`. Keys stay outside this repository.

## What we learned across runs

- **Every loop needs an end.** Run-1 (20 Nov, 4/4 in 4 h 55 min) froze a stage-2 loop with no end.
  That led to rule 10 in the submitted mandates: every repeated or deferred operation has an owner
  for what makes progress and what ends it.
- **Every wait needs an end.** Run-2 stalled on a handoff stuck in Band's queue; the submitted
  mandates add acknowledgements and bounded waits. Run-4 showed the remaining gap: when the
  platform stops a seat, the seats waiting for it are asleep too. Next: check capacity before the
  dispatch and keep a bounded wait in whichever seat is waiting.

The run submitted here used the mandates in `mandates/` exactly as committed.
