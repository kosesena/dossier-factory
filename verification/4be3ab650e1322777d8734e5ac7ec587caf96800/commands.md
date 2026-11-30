# Reproduce S1-R4

Exact candidate `4be3ab650e1322777d8734e5ac7ec587caf96800`; clean detached clone `run-4/verify/candidate-r4`. Image config `sha256:860a40d0c267d64204efd96a77406e874a698bafc0027c9cdb6589c55be250b0`. Python3.12/webrouter0.17.0. All service instances CPU2/memory3GiB,PORT8081; internal Docker network only. Driver directory `/Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/r4`; evidence directory can substitute as mount source.

```sh
git clone --no-hardlinks /Users/kosesena/Desktop/dossier-factory/band-work/run-4/result /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r4
git -C /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r4 checkout --detach 4be3ab650e1322777d8734e5ac7ec587caf96800
/usr/local/bin/docker build -t s1-verify-r4 /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r4/stage-1
/usr/local/bin/docker network create --internal s1-verify-r4
/usr/local/bin/docker run -d --name s1-verify-controlled-r4 --network s1-verify-r4 --user 0 -v /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/r4:/review:ro --entrypoint python s1-verify-r4 /review/controlled_provider.py
/usr/local/bin/docker run -d --name s1-verify-controlled-svc-r4 --network s1-verify-r4 --cpus 2 --memory 3g -e PORT=8081 -e NIMBLE_API_KEY=local -e NIMBLE_BASE_URL=http://s1-verify-controlled-r4:8080/nimble s1-verify-r4
/usr/local/bin/docker run --rm --network s1-verify-r4 --user 0 -v /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/r4:/review -w /review --entrypoint python s1-verify-r4 controlled_http.py
```

This runs20 finite scenarios; see plan and verdict for D10 classification. Do not discard failing rows. To show the final newline survives WebRouter, immediately after the final500-char scenario use the driver command with `-e NIMBLE_API_KEY=local -e NIMBLE_BASE_URL=http://s1-verify-controlled-r4:8080/nimble` and script `sdk_witness.py` (direct SDK observation only, not a dossier build).

Isolated timing recheck after other workloads finish: restart the owned service container, run `controlled_isolated.py` with the same driver command. It runs only the original permanently-refusing-extract scenario. Initial overlapping-workload observations remain in controlled-http-r4.json; the separate isolated file records the recheck.

Sample/load setup:

```sh
/usr/local/bin/docker run -d --name s1-verify-web-r4 --network s1-verify-r4 --network-alias web -e MOCK_ADMIN_TOKEN=local-admin -v /Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026/challenges/dossier/web/corpus/sample:/data/corpus:ro df-dossier-mockweb
/usr/local/bin/docker run -d --name s1-verify-svc-r4 --network s1-verify-r4 --cpus 2 --memory 3g -e PORT=8081 -e NIMBLE_API_KEY=local -e NIMBLE_BASE_URL=http://web:8080/nimble s1-verify-r4
```

Using same driver command invoke sequentially `load50.py` and `review.py --service http://s1-verify-svc-r4:8081 --mock http://web:8080 --expected expected-epoch0.json --out sample-r4.json --sha 4be3ab650e1322777d8734e5ac7ec587caf96800 --sections corpus`. The committed load summary preserves check rows, metrics and per-domain values; verbose raw local load log is not needed for the verdict.

F1 all500: start `fault_server.py` in container s1-verify-fault-r4 like the controlled provider, and same-image service s1-verify-slow-svc-r4 with base URL http://s1-verify-fault-r4:8080/nimble. Invoke `slow_http.py`. Initial run overlapped other workloads (saved slow-http-overlap-r4.json). Both owned containers were restarted after all other load/harness work finished, and slow_http.py rerun into slow-http-r4.json; retain both observations.

New fallback sensitivity, sequential separate disposable processes: same driver mount/workdir with `--network none -e NIMBLE_BASE_URL=http://local.test/nimble`; invoke `snippet_sensitivity.py`, then `snippet_sensitivity.py --fault`. The one fault makes Evidence.add_snippet a no-op in memory. Expected control CEOknown, faultCEOunknown; candidate files untouched.

From `/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026`:

```sh
.venv/bin/python -m harness run --track dossier --repo /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r4 --stage 1 --mode isolated --out /Users/kosesena/Desktop/dossier-factory/band-work/run-4/checks/s1-verify-r4
.venv/bin/python -m harness check /Users/kosesena/Desktop/dossier-factory/band-work/run-4/result --track dossier
```

Remove only owned s1-verify-{controlled,controlled-svc,web,svc,fault,slow-svc}-r4 containers, then s1-verify-r4 network. Never remove other seats' resources. No live requests. No full exports/tokens persisted.
