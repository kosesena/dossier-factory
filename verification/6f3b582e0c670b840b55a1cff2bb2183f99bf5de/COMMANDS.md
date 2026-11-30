# S4-R4 reproducibility

Candidate `6f3b582e0c670b840b55a1cff2bb2183f99bf5de`; clean detached clone `/Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-s4-r4`. Review working directory `/Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/s4/r4`. These sources and outputs are copied into this verdict bundle. To rerun using the original paths, place the bundled drivers/fixtures in that review directory and clone the exact SHA into the candidate directory; use fresh disposable resources, not another agent's containers. The retained scripts use only mock/local credentials and public dossier results; full exports and tokens stay in memory.

`plan.md` records the finite clauses, thresholds, stop condition and D4-13 expectations before execution. `scope.json` records the changed files and frozen-stage equality. `commands-pure.json`, `commands-origins.json`, `commands-remaining.json`, `commands-sample.json`, `commands-ui.json` and `commands-harness.json` record actual commands/bounds/results. All UI/provider/harness workloads were serialized. No live provider billing is claimed.

From the dossier-factory workspace, initial controls:

```sh
python3 -B band-work/run-4/verify/s4/r4/repro_setup.py band-work/run-4/verify/candidate-s4-r4/stage-4
python3 -B band-work/run-4/verify/s4/r4/origin_matrix.py
python3 -B band-work/run-4/verify/s4/r4/import_origin.py
python3 -B band-work/run-4/verify/s4/r4/import_batch.py
python3 -B band-work/run-4/verify/s4/r4/hosts_setup.py
python3 -B band-work/run-4/verify/s4/r4/extra_setup.py
python3 -B band-work/run-4/verify/s4/r4/host_review.py
python3 -B band-work/run-4/verify/s4/r4/fallback_review.py
python3 -B band-work/run-4/verify/s4/r4/holdback_setup.py
python3 -B band-work/run-4/verify/s4/r4/run_regressions.py origins
python3 -B band-work/run-4/verify/s4/r4/run_pure.py
python3 -B band-work/run-4/verify/s4/r4/run_remaining.py
python3 -B band-work/run-4/verify/s4/r4/run_harness.py
```

The successful rerun order above creates the dedicated member provider before `run_regressions.py origins`; initial setup-error logs are retained separately. `run_pure.py` enforces a30s external bound for the independent4096-string property and makes the deliberate permissive-case fault only in a temporary copy. It then runs malformed/zone URL40, pure lineage/investor153, supplied48 tests and a copied version of core's `s4_regress_emittable.py`. Independent expectations are in lineage_oracle.py and origin-shape-expectations.json; builder property output is supplementary, not the independent oracle.

`run_remaining.py` runs batch-model, real accepted-stage upgrades, failed/in-flight exports, sample/economy and UI. The current batch-model replays changed origin imports with batch ownership; budget/reservation scheduling and load are reused from R3 as explained in REUSE-AND-INSPECTION.md. `run_harness.py` uses the kickoff virtualenv and runs stage4 followed by `--all`, each isolated, on the exact clean clone. The harness output directories are checks/s4-verify-r4 and checks/s4-verify-all-r4; their machine-readable reports/counts are included here.

Before the evidence commit, from `/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026`:

```sh
.venv/bin/python -m harness check /Users/kosesena/Desktop/dossier-factory/band-work/run-4/result --track dossier
```

Only the four pending human artifacts are expected. Cleanup uses each exact container ID in owned-resources.json after confirming its name; never stop generic Docker/process patterns. No product files were edited.
