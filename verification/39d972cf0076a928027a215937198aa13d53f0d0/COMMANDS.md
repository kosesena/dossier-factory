# Reproduction — exact S3-R2

Candidate `39d972cf0076a928027a215937198aa13d53f0d0`. All commands use disposable local services. Never run reset/import helpers against personal state. Private exports stay in process memory.

```sh
git clone --no-hardlinks /Users/kosesena/Desktop/dossier-factory/band-work/run-4/result /absolute/new-clean-clone
git -C /absolute/new-clean-clone checkout --detach 39d972cf0076a928027a215937198aa13d53f0d0
cd /absolute/copy-of-this-evidence
python3 repro_setup.py /absolute/new-clean-clone/stage-3
```

`PY` below means `/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026/.venv/bin/python`; `SDKPY` means `/Users/kosesena/Desktop/dossier-factory/band-work/run-4/checks/core/venv/bin/python`. This directory includes the independent oracle, expected sets, HTTP helpers and temporal corpus. The shipped mock sample remains at the path in setup. Accepted S1/S2 images are `s1-verify-r6` and `s2-verify-r5`; build them from accepted commits a20e6fafc265b91862675e2b3ca908c47de09d6e and5b760f1c1bfafd804f77ca4b32861a322263be43 if absent.

Run sequentially:

```sh
PY temporal_review.py --service http://127.0.0.1:18921 --mock http://127.0.0.1:18922 --expected expected-temporal.json --out temporal.json --sha 39d972cf0076a928027a215937198aa13d53f0d0
PY restart_spending.py
PY import_temporal_checks.py
PY upgrade_temporal.py
PY import_model_review.py
PY import_unknown_field.py
PY sample_review.py --service http://127.0.0.1:18931 --mock http://127.0.0.1:18932 --audit http://127.0.0.1:18933 --expected expected-epoch0.json --out sample-epoch0.json --sha 39d972cf0076a928027a215937198aa13d53f0d0
PY sample_review.py --service http://127.0.0.1:18931 --mock http://127.0.0.1:18932 --audit http://127.0.0.1:18933 --expected expected-epoch0.json --sections rate_limits --out rates.json --sha 39d972cf0076a928027a215937198aa13d53f0d0
PY load50.py
PY mixed_concurrency.py
SDKPY -B budget_probe.py /absolute/new-clean-clone/stage-3
PY cancel_rates.py
PY unanswered_review.py
PY temporal_limits.py
```

`unanswered_review.py` must precede `temporal_limits.py` on a fresh unanswered provider because its log is append-only. Both are bounded90-second checks; normal calls <=5 seconds, controls <=10. `import_unknown_field.py` is the sole mandatory failure reproduction: valid control204; one candidate field changed to `bogus`; actual500 vs expected422, with atomicity preserved.

For the independent arrival barrier:

```sh
docker run -d --name s3-verify-r2-barrier --network s3-verify-r2-net --network-alias barrier -p 18944:8080 -v /absolute/copy-of-this-evidence/reservation_provider.py:/provider.py:ro python:3.12-slim python /provider.py
docker run -d --name s3-verify-r2-reserved --network s3-verify-r2-net --cpus 2 --memory 3g -p 18945:8081 -e PORT=8081 -e NIMBLE_API_KEY=local -e NIMBLE_BASE_URL=http://barrier:8080/nimble s3-verify-r2
PY reservation_review.py
PY reservation_fault_setup.py /absolute/new-clean-clone/stage-3
docker run -d --name s3-verify-r2-reservation-fault --network s3-verify-r2-net --cpus 2 --memory 3g -p 18946:8081 -e PORT=8081 -e NIMBLE_API_KEY=local -e NIMBLE_BASE_URL=http://barrier:8080/nimble -v /absolute/copy-of-this-evidence/reservation-fault-app:/srv/app:ro s3-verify-r2
PY reservation_review.py --container s3-verify-r2-reservation-fault --port 18946 --fault-only --out reservation-fault.json
PY export_controls.py
```

The review's initial copied setup used network label `s3-verify-r1-net`; image and container provenance are recorded in REVIEWER-NOTES.md. The corrected fresh reproduction uses R2 consistently. The candidate control must pass before running the fault; the fault is expected to fail the two spending assertions, proving sensitivity. It does not alter the candidate checkout/image.

Harness, run alone from the kickoff repository:

```sh
.venv/bin/python -m harness run --track dossier --repo /absolute/new-clean-clone --stage 3 --mode isolated --out /absolute/new-harness-output
```

This review output was `/Users/kosesena/Desktop/dossier-factory/band-work/run-4/checks/s3-verify-r2`. Counts/logs for stages1–3 are included. No stage4 log/spec is needed. Stop/remove only the exact named containers created by setup and barrier/fault commands, then their network. Keep accepted stage1/2 images intact.
