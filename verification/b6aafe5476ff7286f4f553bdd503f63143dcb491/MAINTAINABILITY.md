# Finite Stage 3 maintainability review

Exact candidate b6aafe5476ff7286f4f553bdd503f63143dcb491. One broad sweep; no product edits. Paths below are relative to stage-3/.

| Item | Inspection and judgement |
|---|---|
| Structure | `app/research/versions.py:20` and `changes.py` isolate pure temporal rules; `app/history.py:64` applies ready records/history/feed in one synchronous path. Clear boundaries. `app/storage.py:55` uses a transaction with rollback. Spending never reaching this boundary is F1, not offset by this structure. |
| Naming | `app/history.py:103` snapshot_at, `versions_at:116`, and `app/research/pages.py:75` true_from describe their contracts. Candidate identity is explicit at history.py:22. No blocking naming issue. |
| Duplication | `app/snapshot.py:93` reconstructs builds separately from history.py's ready path; `_add_changes:176` compares a reduced history/feed identity. It misses cross-record relationships (F2). Reusing/replaying one canonical transition model would reduce divergence; this is explanatory advice, not an additional release gate. |
| Dead code | Bounded search of changed app modules found no TODO/FIXME or unimplemented branch. The `pass` at research/pages.py:84 is the documented invalid-date fallback. No additional finding. |
| How to run | `RUN.md:6` gives Docker/PORT startup; `RUN.md:16` documents DATA_DIR and same-container lifetime; lines24–28 give mock endpoints. These suffice for reproduction. The sentence at line3 mentions running without Docker before a Docker example: minor wording note only. |

Mandatory code findings remain F1 (builds.py on_spend / storage serialization) and F2 (snapshot.py/imported_fields.py temporal relationships). No unrelated quality change is requested during this review.
