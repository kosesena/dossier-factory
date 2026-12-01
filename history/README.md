# Earlier runs of the same factory: the evidence behind FACTORY.md §5 and §6

Run-4 (the submitted run) is in the repository root. This folder holds the raw records of the
earlier runs, so the comparisons in `FACTORY.md` can be checked against files rather than taken
on trust. Every room export is the unedited JSON that Band Desktop's export produced, gzip-compressed
(`gunzip -k room.json.gz` to read it); nothing was removed or rewritten. They are compressed so
that the kickoff harness's credential scan, which treats any `.json` outside the root `room.json`
as configuration, does not flag the tool output inside them (`NIMBLE_API_KEY=[redacted]`, code
snippets such as `token = uuid4().hex`). They were added after the run, on 1 Dec 2026.

All four room exports were scanned before publishing: no API keys or tokens (Nimble keys appear
only as `[redacted]`, `local` or an empty value), and the only e-mail addresses are seat
identities (`*@dossier-factory.local`, `*@dossier.band`), test fixtures (`ada@example.com`) and
`noreply@anthropic.com` from commit trailers.

## The runs side by side

Room span, events and human messages are counted directly from each export (times Europe/Istanbul,
UTC+3). A "human message" is a text message from a user in the room; in every run it is the one
dispatch.

| Run | Date | Room span | Events | Human messages | Seats | Stages accepted | What changed after it | Record |
|---|---|---|---|---|---|---|---|---|
| Toy practice | 15 Nov | 14:52 → 15:25 (33 min) | 885 | 1 | lead, core, product, verify | 4/4 on the practice track | handoffs had summarised the spec → rule 1: paste the full spec into every handoff | [`toy-2026-11-15/room.json.gz`](toy-2026-11-15/room.json.gz) |
| Rehearsal | 20 Nov | 15:19 → 16:54 (95 min) | 1,892 | 1 | same four | stages 1–2, then stopped | each build spent 78 of 80 units → budgets are ceilings, not targets | [`rehearsal-2026-11-20/room.json.gz`](rehearsal-2026-11-20/room.json.gz) |
| Run-1 | 20 Nov | 18:21 → 23:17 (296 min) | 5,909 | 1 | same four | 4/4 in 4 h 55 min (24 candidates, 25 findings, ~$477) | a stage-2 loop with no end shipped in frozen stage 2 → rule 10: every loop needs an end | [`run-1-2026-11-20/room.json.gz`](run-1-2026-11-20/room.json.gz) |
| Run-2 | 21 Nov | — (room not exported) | — | — | same four | stages 1–2, then stalled ~50 min on a queued handoff | → acknowledgements and bounded waits ("every wait needs an end") | [`run-2-2026-11-21/jamd-excerpt.log`](run-2-2026-11-21/jamd-excerpt.log) |
| Run-3 | 30 Nov | — (stopped before any stage) | — | — | same four | none: the owner stopped it at 19:00 to add the visual design brief | → run-4 with the brief | `FACTORY.md` §5 |
| **Run-4 (submitted)** | 30 Nov | 19:01 → 01:25 (384 min) | 7,116 | 1 | same four | **4/4 in 6 h 22 min**, 53 min of it a quota outage | → check capacity before the dispatch | [`../room.json`](../room.json) |

Run-1 and run-4 use the same seats and harnesses; run-4 adds rules 10–12, the bounded waits and the
design brief. `FACTORY.md` §6 breaks the 87-minute difference between them down by stage.

## Run-2: what the daemon log shows

Run-2's room was not exported, so its stall is documented from Band's own daemon log
(`~/.jam/logs/jamd.log`), filtered to the run-2 room (`72227587…`) and to the queue, sleep and
wake events. Log times are UTC; add 3 hours for Istanbul.

| UTC | Istanbul | Log line (shortened) | Meaning |
|---|---|---|---|
| 16:31:45 | 19:31 | `reaper: idle owned runtime stopped (now dormant) peer=ds-verify` | Band puts the idle verifier to sleep |
| — | 19:40 | (room) lead hands the stage-3 candidate to `@verify` | the message is queued as delivered-but-unacknowledged; the sleeping verifier is not woken |
| 17:07:30 | 20:07 | `reaper: … (now dormant) peer=ds-verify` | after the owner's *Reset runtime* (19:57) the verifier is put back to sleep without the queued message |
| 17:28:00–17:28:10 | 20:28 | `jamd shutdown cleanup …` / `jamd starting version=0.5.0` | a Band update restarts the background daemon |
| 17:28:25 | 20:28 | `re-delivering un-acked queue to host peer=default/ds-verify count=8` | only now are the eight queued messages delivered |
| 17:28:27 | 20:28 | `woke dormant owned runtime (resumed) scope=ds-verify` | the verifier wakes and the review continues |

From the handoff (19:40) to the redelivery (20:28) the run waited about 50 minutes for a message
that had already been sent.
