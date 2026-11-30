# Dossier factory

**Band Dark Factory Buildathon 2026 · track: Dossier · team: Sena Köse (solo)**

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

## Result of this run

- **All four stages accepted** in 6 h 22 min from one dispatch (30 Nov 2026 19:02 → 1 Dec 01:25),
  about 53 min of which was a platform quota outage (below).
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

## How to read this repository

| Path | What it is |
|---|---|
| `FACTORY.md` | the factory: seats, how to stand it up, design choices and why, what failed, cost and time, how bad work is caught |
| `mandates/` | one file per seat; generic — no endpoint, field or test of this track |
| `room.json` | the full room, exported from Band; the only human message is the dispatch |
| `stage-1/` … `stage-4/` | one complete, buildable service per stage; each later stage started as a copy of the accepted earlier one |
| `verification/<sha>/` | `@verify`'s plan, evidence and `REPORT.md` for every reviewed candidate; tags `stage-N-accepted` point at the PASS |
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
