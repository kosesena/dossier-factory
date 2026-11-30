# Explicit reuse for S3-R3

Candidate cce3ea89048dfc1decbca778963264681407000e compared with R2 39d972cf0076a928027a215937198aa13d53f0d0 changes only imported_fields.py, snapshot.py, NOTES.md and tests. PROVENANCE.json records exact image-file hashes, clean clone and empty diffs for research, builds, storage, history, web and dependencies. Accepted stage1/2 are unchanged.

R2 evidence is committed under `verification/39d972cf0076a928027a215937198aa13d53f0d0/` (45457ede5fcba0d3c0e4c7872ad8b6be5a426a33). Reuse, not claimed rerun:

- D3-7 reservation/refund107, original restart63, actual50builds275 (max3.9844/3.9858s at0/.9delay,3982 aggregate units each,max80), concurrent feed19, cancellation42, unanswered13, failed-refresh/clock44 and budget simulation80. Those provider/build/storage functions are byte-identical. Current real-import/upgrade checks additionally exercise the changed snapshot reader used by persistence.
- Eight-epoch temporal590, sample888 (129 candidates/81 fields/942 units), refusal211, failed-old/in-flight exports108. The selection, temporal, version and accounting implementation is unchanged. Current temporal-import31+64 and real S1/S2/S3 upgrades974 verify the modified import boundary instead of relying on older import outcomes.
- R1 web/UI/layout/browser-upgrade/visual evidence remains applicable because web files are still unchanged. See R1 `verification/b6aafe5476ff7286f4f553bdd503f63143dcb491/VISUAL.md` and R2 REUSE.md. No new screenshot is claimed.
- R1 independent pinned strategy replay/rescore remains A951/B942, both129 candidates/81 fields at epoch0 and131/80 at epoch1. B epoch0 local proxy942/81=11.62963 units/correct field. Original epoch1 Brightwater discovery miss and sample-tuned search limitations remain recorded. No current efficiency rerun is claimed.
- Once-per-stage broad maintainability sweep remains R1's; changed code is inspected in CHANGED-CODE.md. Earlier deliberate temporal/spending faults remain valid because those functions/checks are unchanged; a new import acceptance fault demonstrates the changed boundary's sensitivity.

The current harness is rerun because import/upgrade handling changed. Unchanged evidence is linked, not presented as a fresh observation. No live-provider, exhaustive-input or arbitrary-load claim follows from this finite review.
