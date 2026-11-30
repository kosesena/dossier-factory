# Reproduce S3-R3

Exact candidate cce3ea89048dfc1decbca778963264681407000e. Use a clean detached clone and only disposable local instances: these drivers reset/import state. Private exports/tokens remain in process memory.

```sh
git clone --no-hardlinks /Users/kosesena/Desktop/dossier-factory/band-work/run-4/result /absolute/new-clone
git -C /absolute/new-clone checkout --detach cce3ea89048dfc1decbca778963264681407000e
cd /absolute/copy-of-this-evidence
python3 repro_setup.py /absolute/new-clone/stage-3
```

Setup requires the built `dossier-web`, accepted `s1-verify-r6` and `s2-verify-r5` images and the shipped sample corpus at the absolute path in the script. Accepted source commits are a20e6fafc265b91862675e2b3ca908c47de09d6e and5b760f1c1bfafd804f77ca4b32861a322263be43. The independent temporal fixture and frozen expected sets are included. The audit proxy uses direct same-network sampleweb, correcting the initial host-path timeout documented separately.

In the following commands, `PY` means `/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026/.venv/bin/python`. Run sequentially:

```sh
PY import_unknown_field.py
PY import_temporal_checks.py
PY import_model_review.py
PY import_enum_review.py
PY upgrade_temporal.py
```

Expected:17,31,64,170,974 assertion rows respectively, all pass. F3 and every invalid-model case reject422 validation_failed atomically; malformed JSON/non-object envelope is400. Valid exports import204. D3-8 reversed-time control is synthetic import, not a public clock-backward operation. Timeouts are5s normal/10s control,30s build watchdog,60s startup.

Fault sensitivity, only after the candidate F3 control passes:

```sh
PY import_fault_setup.py /absolute/new-clone/stage-3
docker run -d --name s3-verify-r3-import-fault --network s3-verify-r3-net --cpus 2 --memory 3g -p 18946:8081 -e PORT=8081 -e NIMBLE_API_KEY=local -e NIMBLE_BASE_URL=http://web:8080/nimble -v /absolute/copy-of-this-evidence/import-fault-app:/srv/app:ro s3-verify-r3
# Wait until http://127.0.0.1:18946/health is200 (bounded60s).
PY import_fault_review.py
```

The one deliberate behavior maps bogus field to ceo, so invalid import is accepted204. The expected rejection assertion must fail; other control rows pass. Candidate source/image remains unchanged.

Supplied tests:

```sh
docker run --rm --name s3-verify-r3-unit -v /absolute/new-clone/stage-3/tests:/review-tests:ro s3-verify-r3 python -B -m unittest discover -s /review-tests
```

Harness, alone from `/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026`:

```sh
.venv/bin/python -m harness run --track dossier --repo /absolute/new-clone --stage 3 --mode isolated --out /absolute/new-harness-output
```

Observed20 supplied unit tests and harness122/12/9 pass. This run used checks/s3-verify-r3. Only stage1–3 logs/counts are included. Stop/remove exact owned setup/fault containers and their network after use; do not remove another participant's resources. Source/image SHA-256s and cleanup IDs are recorded separately.
