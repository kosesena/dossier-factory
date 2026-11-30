# Reproduce exact S1-R3

Candidate839c45ec583f08dc181cbf43e1e04d75aa9bf555. All paths below are under the allowed run4 workspace except the kickoff checkout. Image ID sha256:872bf5ce136b761f52c391389dd416311708e0b938cceea5039d88e86d9afd05. Candidate image uses Python3.12/webrouter0.17.0. Independent drivers use stdlib and the saved oracle.

```sh
git clone --no-hardlinks /Users/kosesena/Desktop/dossier-factory/band-work/run-4/result /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r3
git -C /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r3 checkout --detach 839c45ec583f08dc181cbf43e1e04d75aa9bf555
/usr/local/bin/docker build -t s1-verify-r3 /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r3/stage-1
/usr/local/bin/docker network create --internal s1-verify-r3
```

Drivers live at `/Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/r3`; the committed evidence directory can substitute as the mount source. Script outputs require a writable mount. Start actual controlled server/service:

```sh
/usr/local/bin/docker run -d --name s1-verify-controlled-r3 --network s1-verify-r3 --user 0 -v /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/r3:/review:ro --entrypoint python s1-verify-r3 /review/controlled_provider.py
/usr/local/bin/docker run -d --name s1-verify-controlled-svc-r3 --network s1-verify-r3 --cpus 2 --memory 3g -e PORT=8081 -e NIMBLE_API_KEY=local -e NIMBLE_BASE_URL=http://s1-verify-controlled-r3:8080/nimble s1-verify-r3
/usr/local/bin/docker run --rm --network s1-verify-r3 --user 0 -v /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/r3:/review -w /review --entrypoint python s1-verify-r3 controlled_http.py
/usr/local/bin/docker run --rm --network none --user 0 -v /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/r3:/review -w /review --entrypoint python s1-verify-r3 controlled_support.py
```

Five scenarios run sequentially with fresh service fixture/provider counters: nofault,one429,three429 at0.95s;three429 at1s;successful-search/permanently-refusing-extract at0.95s. Expected all known/timed/spend checks true; actual last CEO unknown. At nominal1s, the raw provider-duration<=1 row is false due scheduling overhead (condition gap, not product failure). See verdict for precise classification.

Sample/load setup (mock image was built from kickoff by harness):

```sh
/usr/local/bin/docker run -d --name s1-verify-web-r3 --network s1-verify-r3 --network-alias web -e MOCK_ADMIN_TOKEN=local-admin -v /Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026/challenges/dossier/web/corpus/sample:/data/corpus:ro df-dossier-mockweb
/usr/local/bin/docker run -d --name s1-verify-svc-r3 --network s1-verify-r3 --cpus 2 --memory 3g -e PORT=8081 -e NIMBLE_API_KEY=local -e NIMBLE_BASE_URL=http://web:8080/nimble s1-verify-r3
```

Using the same driver-container command/mount above, invoke sequentially `load50.py`, then `review.py --service http://s1-verify-svc-r3:8081 --mock http://web:8080 --expected expected-epoch0.json --out sample-r3.json --sha 839c45ec583f08dc181cbf43e1e04d75aa9bf555 --sections corpus`. Each resets state. Raw load50 output stays in scratch; committed summary preserves check rows, per-domain metrics, dossiers and aggregate price counts.

Original all500 F1: start `fault_server.py` like controlled_provider as container `s1-verify-fault-r3`; start another same-image CPU2/mem3g service `s1-verify-slow-svc-r3` with NIMBLE_BASE_URL=http://s1-verify-fault-r3:8080/nimble. Invoke `slow_http.py` using driver command.

Retry sensitivity: run with `--network none -e NIMBLE_BASE_URL=http://local.test/nimble` and same mount/workdir, invoke `retry_sensitivity.py` then `retry_sensitivity.py --fault`. The second changes just an in-memory constant in a disposable process; no source writes. Expected controlcomplete33units,faultCEOunknown32units. Both observed.

From kickoff `/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026`:

```sh
.venv/bin/python -m harness run --track dossier --repo /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r3 --stage 1 --mode isolated --out /Users/kosesena/Desktop/dossier-factory/band-work/run-4/checks/s1-verify-r3
.venv/bin/python -m harness check /Users/kosesena/Desktop/dossier-factory/band-work/run-4/result --track dossier
```

Stage1 harness122pass; only four human artifacts missing in offline check. Clean up only the six named owned containers, then network s1-verify-r3. Candidate clone status stays clean. No live provider use, no saved full exports/tokens.
