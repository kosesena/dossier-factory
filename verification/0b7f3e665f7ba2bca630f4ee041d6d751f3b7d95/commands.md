# Exact-SHA S1-R2 reproduction

Candidate: `0b7f3e665f7ba2bca630f4ee041d6d751f3b7d95`; clean clone `/Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r2`.
Driver working directory: `/Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/r2` (mount it as `/review`). Evidence copies can be used instead by substituting their absolute directory as the mount source.

```sh
git clone --no-hardlinks /Users/kosesena/Desktop/dossier-factory/band-work/run-4/result /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r2
git -C /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r2 checkout --detach 0b7f3e665f7ba2bca630f4ee041d6d751f3b7d95
git -C /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r2 status --porcelain
/usr/local/bin/docker build -t s1-verify-r2 /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r2/stage-1
/usr/local/bin/docker network create --internal s1-verify-r2
```

Image ID: `sha256:a80b901fb06500b80946b1380c570be080ed0f235285d51173c39f5e574b8d3e`. Runtime Python3.12, webrouter0.17.0, Starlette1.10.0, uvicorn0.55.0. Mock image `df-dossier-mockweb` built by the provided harness from kickoff. Service runs as the Dockerfile specifies, CPU2/memory3GiB, PORT8081. No outbound internet on the internal network.

Actual R2-F1 HTTP reproduction:

```sh
/usr/local/bin/docker run -d --name s1-verify-controlled-r2 --network s1-verify-r2 --user 0 -v /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/r2:/review:ro --entrypoint python s1-verify-r2 /review/controlled_provider.py
/usr/local/bin/docker run -d --name s1-verify-controlled-svc-r2 --network s1-verify-r2 --cpus 2 --memory 3g -e PORT=8081 -e NIMBLE_API_KEY=local -e NIMBLE_BASE_URL=http://s1-verify-controlled-r2:8080/nimble s1-verify-r2
/usr/local/bin/docker run --rm --network s1-verify-r2 --user 0 -v /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/r2:/review -w /review --entrypoint python s1-verify-r2 controlled_http.py
```

Expected: both fields known in all three scenarios; actual third CEO unknown. Script captures each provider status/duration, served text, dossier and elapsed time. It waits for health up to60 seconds and bounds each terminal poll at30 seconds.

Sample/load/regression service:

```sh
/usr/local/bin/docker run -d --name s1-verify-web-r2 --network s1-verify-r2 --network-alias web -e MOCK_ADMIN_TOKEN=local-admin -v /Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026/challenges/dossier/web/corpus/sample:/data/corpus:ro df-dossier-mockweb
/usr/local/bin/docker run -d --name s1-verify-svc-r2 --network s1-verify-r2 --cpus 2 --memory 3g -e PORT=8081 -e NIMBLE_API_KEY=local -e NIMBLE_BASE_URL=http://web:8080/nimble s1-verify-r2
```

Use the same driver-container command/mount as above, replacing `controlled_http.py` with `supplement.py`, `load50.py`, `roundtrip.py`, or:

```text
review.py --service http://s1-verify-svc-r2:8081 --mock http://web:8080 --expected expected-epoch0.json --out regression-r2.json --sha 0b7f3e665f7ba2bca630f4ee041d6d751f3b7d95
```

Run these sequentially on the sample service since each resets it. For original F1, run `fault_server.py` as `s1-verify-fault-r2`, and a second same-image service `s1-verify-slow-svc-r2` with base URL `http://s1-verify-fault-r2:8080/nimble`; invoke `slow_http.py`.

Simulated checks use `--network none`, mount/workdir as above, and `--entrypoint python`: invoke `completeness.py` with `-e NIMBLE_BASE_URL=http://local.test/nimble`; invoke `reservation_check.py` without and then with `--fault`. Candidate source remains intact; the fault replaces one instance's preflight predicate in a disposable process. Expected control80 units, fault125 units.

Pinned baseline replay:

```sh
git -C /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r2 worktree add --detach /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/r2/baseline-ea ea05cecadd789f4ecf75979cc29e4849f62b4063
/usr/local/bin/docker run -d --name s1-verify-baseline-web-r2 --network s1-verify-r2 -e MOCK_ADMIN_TOKEN=local-admin -v /Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026/challenges/dossier/web/corpus/sample:/data/corpus:ro df-dossier-mockweb
/usr/local/bin/docker run --rm --network s1-verify-r2 --user 0 -v /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/r2:/review -v /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/r2/baseline-ea:/baseline:ro -v /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r2/evidence/s1-core-efficiency:/pinned:ro -w /review --entrypoint python s1-verify-r2 baseline_replay.py
```

From kickoff checkout, serialized harness and offline check:

```sh
.venv/bin/python -m harness run --track dossier --repo /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r2 --stage 1 --mode isolated --out /Users/kosesena/Desktop/dossier-factory/band-work/run-4/checks/s1-verify-r2
.venv/bin/python -m harness check /Users/kosesena/Desktop/dossier-factory/band-work/run-4/result --track dossier
```

Harness122 passed. Offline check reports four expected human artifacts. All synthetic fixtures and logs are local; full account/token exports are not written. Only these explicitly owned containers/network are removed during cleanup.
