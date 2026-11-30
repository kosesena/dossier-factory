# Reproduce exact S1-R6

Candidate `a20e6fafc265b91862675e2b3ca908c47de09d6e`, clean detached clone `/Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r6`. Image config `sha256:b765995995f6483eaa5d8661bb45e8b364aa556c4f7444801c409b78b50a86be`. Service Python3.12/webrouter0.17.0,CPU2/memory3GiB,PORT8081. Internal Docker network and local dummy provider key only. Timing-sensitive runs are serialized, with no load or harness run overlapping them.

```sh
git clone --no-hardlinks /Users/kosesena/Desktop/dossier-factory/band-work/run-4/result /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r6
git -C /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r6 checkout --detach a20e6fafc265b91862675e2b3ca908c47de09d6e
/usr/local/bin/docker build -t s1-verify-r6 /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r6/stage-1
/usr/local/bin/docker network create --internal s1-verify-r6
/usr/local/bin/docker run -d --name s1-verify-controlled-r6 --network s1-verify-r6 --user 0 -v /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/r6:/review:ro --entrypoint python s1-verify-r6 /review/controlled_provider.py
/usr/local/bin/docker run -d --name s1-verify-controlled-svc-r6 --network s1-verify-r6 --cpus 2 --memory 3g -e PORT=8081 -e NIMBLE_API_KEY=local -e NIMBLE_BASE_URL=http://s1-verify-controlled-r6:8080/nimble s1-verify-r6
/usr/local/bin/docker run --rm --network s1-verify-r6 --user 0 -v /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/r6:/review -w /review --entrypoint python s1-verify-r6 linebreaks.py
```

The driver mount may instead point to this committed evidence directory. With the same driver command run `controlled_http.py` then `independent_texts.py`, sequentially. Expected: all19 boundary cases,32 D10 cases and6 P3/P5 cases pass. All polls have30-second terminal watchdogs; each case saves public served text, independently checked values/citations, actual provider duration and external cost. No tokens/full exports saved.

After the passing CR control, start the disposable boundary fault:

```sh
/usr/local/bin/docker run -d --name s1-verify-boundary-fault-r6 --network s1-verify-r6 --cpus 2 --memory 3g -e PORT=8081 -e NIMBLE_API_KEY=local -e NIMBLE_BASE_URL=http://s1-verify-controlled-r6:8080/nimble -v /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/r6:/review:ro --entrypoint python s1-verify-r6 /review/boundary_fault_service.py
```

Run `boundary_fault.py` with the driver command. Only the helper is replaced in memory with the obsolete LF-only predicate. Expected: CR case loses CEO and the independent value/citation checks detect it. This is a deliberately broken disposable service, not a candidate failure.

After these finish, run `python3 run_sample.py` from the evidence directory on the host. It starts the local sample mock and exact candidate and invokes the independent corpus review with a180-second external limit. It uses the existing kickoff harness image `df-dossier-mockweb` and read-only sample corpus. Expected792 checks,69 correct fields,436 externally measured units.

Then, alone, from `/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026`:

```sh
.venv/bin/python -m harness run --track dossier --repo /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r6 --stage 1 --mode isolated --out /Users/kosesena/Desktop/dossier-factory/band-work/run-4/checks/s1-verify-r6
.venv/bin/python -m harness check /Users/kosesena/Desktop/dossier-factory/band-work/run-4/result --track dossier
```

Only stage1 counts/log are inspected/copied. Automatic later-stage overshoot is not read. Clean up exactly the five owned containers s1-verify-{controlled,controlled-svc,boundary-fault,web,svc}-r6 and network s1-verify-r6. Never remove other seats' resources. No live provider calls.
