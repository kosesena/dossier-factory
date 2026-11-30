# Focused changed-code check

Candidate cce3ea89048dfc1decbca778963264681407000e. Broad five-item stage review already completed in R1; this follow-up examines the modified input boundary.

| Item | File/line and result |
|---|---|
| Structure | `app/snapshot.py:224` wraps the pure reader before any state swap; expected ApiError validation remains explicit, while listed Python validation errors map to422. Actual invalid and valid controls preserve atomicity. No new structural requirement miss found. |
| Naming | `app/snapshot.py:235` names `read_document` and explains its role without the defensive exception handler. `app/imported_fields.py:85` uses the domain's ALL_FIELDS, avoiding a second list of legal keys. |
| Duplication | `app/imported_fields.py:86` reuses the existing seven-field tuple. Existing exact-key/title/provider/kind rules and temporal replay remain the source of validation. The finite invalid matrix triggered zero defensive-handler log lines. |
| Dead code / boundaries | Removed string-only guard replaced with membership before selection lookups. Invalid strings, null/numeric/bool/list/object and missing keyed entries reject in the bounded matrix; supplied20tests pass. No new unreachable branch or missing-required path observed in the changed code. |
| How to run / Q1 | `NOTES.md:43–46` now states pre-send charging and retained unanswered costs, matching D3-7 and R2's actual measurements. `NOTES.md:86` documents the expanded tests. Q1 is resolved; run dependencies/commands unchanged. |

No quality-only follow-up is requested. General exception mapping is a defensive response, not proof of exhaustive validation; current HTTP rows and zero unexpected-handler logs support only the stated finite scope.
