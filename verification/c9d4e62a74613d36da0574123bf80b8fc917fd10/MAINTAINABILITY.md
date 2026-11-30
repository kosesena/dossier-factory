# Finite Stage 2 maintainability inspection

Candidate c9d4e62a74613d36da0574123bf80b8fc917fd10. This is the once-per-stage broad sweep; later changes still require focused inspection.

| Item | Inspection and result |
|---|---|
| Structure | `stage-2/app/research/build.py:132` orchestrates discovery/render/selection; provider accounting stays in `providers.py:159`; pure `selection.py:33` is shared by build and import. Screens have separate modules. Coherent boundaries; no structural blocker. |
| Naming | `pages.py:48` kind/default and `selection.py:16` rank key describe their purpose. `web/static/js/reads.js:3` and `writes.js:10` express concurrency/retry behavior directly. No naming blocker. |
| Duplication | Selection is centralized rather than copied into import (`imported_fields.py:66`). UI feedback and retry handling are shared (`writes.js:24`). RFC3339 parsing exists in page metadata and application clock for distinct inputs; this is a small future consolidation opportunity, not a requirement failure. |
| Dead code / lifecycle | Build uses all three discovery/render/research paths. No abandoned snippet-evidence fallback remains in Stage2. Optional vendor configuration is documented but not used by the chosen Nimble-only strategy. Dossier timers are stopped on terminal state (`screens/dossier.js:124`); full document navigation discards page timers. No dead-code blocker found in the finite sweep. |
| How to run | `RUN.md:3` has a container build/run command, health URL, configuration and local mock setup. Independently built image, ran service and harness successfully. No run-documentation blocker. |

The stylesheet's tablet breakpoint (`web/static/styles.css:147–151`) does violate the visual brief; that is separately recorded as the mandatory visual finding, not downgraded to maintainability advice. Evidence sections hard-code `card full` (`screens/evidence.js:36`).

Residuals: sample-tuned search phrases and budget-limited page coverage are disclosed in the efficiency record. Generic provider exception handling charges unparseable answers and loses diagnostic detail (`providers.py:207`); production observability advice only. No product code was edited.
