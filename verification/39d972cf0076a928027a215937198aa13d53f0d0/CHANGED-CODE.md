# Focused changed-code review — S3-R2

Candidate `39d972cf0076a928027a215937198aa13d53f0d0`, compared with withdrawn `b6aafe5476ff7286f4f553bdd503f63143dcb491`. This is the change-focused follow-up; the once-per-stage broad sweep remains in R1's MAINTAINABILITY.md.

| Item | Evidence / judgement |
|---|---|
| Structure | `app/storage.py:60` settles interrupted spending in one transaction; `:72` writes each running total; `app/builds.py:32` connects deltas to durable state. Actual first/refresh kills, negative refund controls, double restart and round trips pass. No new structural requirement failure observed. |
| Naming | `app/research/providers.py:178` distinguishes held reservations from reported spending, including negative refunds. `app/history.py:64` explicitly names interrupted records. Names and docstrings explain the changed lifecycle. |
| Duplication | `app/snapshot.py:104` replays the same pure `build_effects` used by completed builds. This removes separate derived-state validation logic. The independent temporal oracle and malformed-state probes validate behavior without using this implementation as the oracle. |
| Dead code / boundaries | Removed field validator is replaced by replay. **F3:** `app/imported_fields.py:85–88` accepts any string field name; `app/history.py:49` indexes the fixed gathered map. Unknown field reaches KeyError/500 instead of422. Valid control and atomicity checks accompany the actual HTTP reproduction. |
| How to run / documentation | `app/research/README.md:9` correctly describes pre-send charges and refunds. **Q1 (quality only):** `stage-3/NOTES.md:43–44` still says an unanswered killed call has not been charged and is not counted. That statement contradicts D3-7 and measured corrected behavior. Run instructions/dependencies otherwise unchanged. |

Candidate and accepted stage1/2 trees remain unchanged by verification. A later documentation or product fix still requires its own integrated SHA.
