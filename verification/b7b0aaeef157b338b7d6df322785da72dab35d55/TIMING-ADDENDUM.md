# Post-review timing-condition note

This read-only audit follows product's delayed report for 6daced1. S4-R3 remains closed/withdrawn BLOCK on F5. No candidate code was executed, no result was rerun and no new verdict is issued.

Saved harness reports provide UTC event windows: verifier stage4 ran21:52:07–21:53:18 and the last --all stage ran21:56:36–21:57:44 on2026-11-30; product's stage4 report ran22:02:18–22:03:33. Those harness windows do not overlap.

Verifier load50 ran for17.951676seconds, approximately21:59:23–21:59:41UTC, reconstructed from its command-log final-write time and monotonic duration. Product's api.txt mtime is21:52:33UTC. That suggests its API/load suite finished earlier, but mtime is not a precise event log and the builder file has no absolute start/end timestamps. The mere existence of verifier containers does not establish simultaneous load; equally, possible contention during earlier verifier work cannot be excluded.

Treat reported elapsed times as actual observations under possible shared-host contention, not uncontended baseline estimates. The candidate's own2CPU/3GiB limits are recorded, all measured build/request limits passed, and scoped mock costs/functional assertions remain intact. F5 is a deterministic import-normalization failure independent of timing. No timing-based failure was asserted. Next integrated review should coordinate workload windows anew; never rerun this withdrawn candidate to obtain cleaner numbers.

timing-addendum.json records the source paths, hashes, report timestamps and the reconstruction limitation. Product's newer fallback/Q1 changes are unreviewed builder evidence and do not expand the R3 verdict to another SHA.
