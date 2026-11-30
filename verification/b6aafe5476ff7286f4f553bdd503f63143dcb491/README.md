# S3-R1 independent evidence

Read VERDICT.md first. Exact candidate b6aafe5476ff7286f4f553bdd503f63143dcb491; BLOCK on F1/F2. PREPARATION.md is the historical pre-implementation plan/kit description, not current execution status. plan.md is the frozen finite plan; all execution distinctions are in VERDICT.md and REVIEWER-NOTES.md.

## Reproduce

These scripts reset/replace disposable test state. They use only local fixture credentials. No external service or production instance is appropriate. Use a clean clone at the exact SHA, Docker, the built kickoff `dossier-web` image, and a Python with webrouter plus Playwright. This review used kickoff `.venv/bin/python` for HTTP/browser drivers and checks/core/venv/bin/python for the pinned engine experiment.

```sh
git clone /Users/kosesena/Desktop/dossier-factory/band-work/run-4/result /absolute/new-clean-clone
git -C /absolute/new-clean-clone checkout --detach b6aafe5476ff7286f4f553bdd503f63143dcb491
python repro_setup.py /absolute/new-clean-clone/stage-3
python temporal_review.py --service http://127.0.0.1:18921 --mock http://127.0.0.1:18922 --expected expected-temporal.json --out temporal.json --sha b6aafe5476ff7286f4f553bdd503f63143dcb491
python restart_spending.py
python import_temporal_checks.py
```

`restart_spending.py` expects the preceding temporal sequence so its idle control has historical answers. The two F1 kill checks reset independently. `import_temporal_checks.py` independently makes its valid two-build state. Exports and tokens stay in memory. `repro_setup.py` shows all ports, mounts, local provider settings and CPU/memory constraints; it refuses name collisions rather than removing anything.

Remaining commands, sequentially (rate/load/harness must not overlap):

```sh
python sample_review.py --service http://127.0.0.1:18931 --mock http://127.0.0.1:18932 --audit http://127.0.0.1:18933 --expected expected-epoch0.json --out sample-epoch0.json --sha b6aafe5476ff7286f4f553bdd503f63143dcb491
python sample_review.py --service http://127.0.0.1:18931 --mock http://127.0.0.1:18932 --audit http://127.0.0.1:18933 --expected expected-epoch1.json --out sample-epoch1.json --sha b6aafe5476ff7286f4f553bdd503f63143dcb491
python sample_review.py --service http://127.0.0.1:18931 --mock http://127.0.0.1:18932 --audit http://127.0.0.1:18933 --expected expected-epoch0.json --out rates.json --sections rate_limits --sha b6aafe5476ff7286f4f553bdd503f63143dcb491
python upgrade_temporal.py
python ui_journey.py
python load50.py
python layout_review.py
python browser_upgrade.py
python temporal_sensitivity.py /absolute/new-clean-clone/stage-3
python efficiency_replay.py /absolute/new-clean-clone/stage-3 18932
python efficiency_score.py
python cancel_rates.py
python unanswered_review.py
python boundary_review.py
python temporal_limits.py
python executive_ui.py
python budget_probe.py /absolute/new-clean-clone/stage-3
python mixed_concurrency.py
```

The boundary corpus is included; `boundary_prepare.py` shows hand-specified values/dates frozen before its HTTP run. `executive_ui.py` consumes that actual result but uses browser interception to isolate the six-field contested-screen rule. The pinned experiment intentionally executes a baseline configuration as well as the chosen engine; its own scoring is superseded by efficiency_score.py.

Accepted source images: S1 s1-verify-r6 at a20e6fafc265b91862675e2b3ca908c47de09d6e; S2 s2-verify-r5 at5b760f1c1bfafd804f77ca4b32861a322263be43. Their build contexts are the frozen accepted stages. `upgrade_temporal.py` uses S1/S2 source accounts and exact same saved source export in memory for paired tests; it does not rely on two fresh sources being equivalent.

Harness, from kickoff with its venv active:

```sh
python -m harness run --track dossier --repo /absolute/new-clean-clone --stage 3 --mode isolated --out /Users/kosesena/Desktop/dossier-factory/band-work/run-4/checks/s3-verify-r1
python -m harness check /Users/kosesena/Desktop/dossier-factory/band-work/run-4/result --track dossier
```

Only stage1/2/3 harness logs/counts are included. A later-stage automatic probe is not an instruction to read its spec/log. Cleanup removes only the ten explicitly named s3-verify-r1 containers from repro_setup.py and their network. resource-check.txt and cleanup.txt record this review's cleanup. No harness slot remains held.
