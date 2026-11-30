# S1-R1 commands and conditions

Exact candidate: `9ef5e42777591712367da9ba59a7cd1710ad55d6`.
Work root: `/Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify`.

```sh
git clone --no-hardlinks /Users/kosesena/Desktop/dossier-factory/band-work/run-4/result /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r1
git -C /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r1 checkout --detach 9ef5e42777591712367da9ba59a7cd1710ad55d6
git -C /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r1 status --porcelain
```

Last command produced no output before and after review. From kickoff checkout:

```sh
.venv/bin/python -m harness run --track dossier --repo /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r1 --stage 1 --mode isolated --out /Users/kosesena/Desktop/dossier-factory/band-work/run-4/checks/s1-verify-r1
```

Manual deployment and review:

```sh
/usr/local/bin/docker build -t s1-verify-r1 /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r1/stage-1
/usr/local/bin/docker network create --internal s1-verify-r1
/usr/local/bin/docker run -d --name s1-verify-web-r1 --network s1-verify-r1 --network-alias web -e MOCK_ADMIN_TOKEN=local-admin -v /Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026/challenges/dossier/web/corpus/sample:/data/corpus:ro -p 127.0.0.1:18082:8080 df-dossier-mockweb
/usr/local/bin/docker run -d --name s1-verify-svc-r1 --network s1-verify-r1 --cpus 2 --memory 3g -e PORT=8081 -e NIMBLE_API_KEY=local -e NIMBLE_BASE_URL=http://web:8080/nimble -e TAVILY_API_KEY=local -e TAVILY_BASE_URL=http://web:8080/tavily -p 127.0.0.1:18081:8081 s1-verify-r1
```

Docker on this host did not publish the internal network ports to localhost; host probe got connection refused. Service was healthy inside the container, so review clients joined that same isolated network. No candidate defect inferred. The harness built `df-dossier-mockweb` from the provided kickoff mock.

Run from the verification directory, with its absolute path mounted at `/review`:

```sh
/usr/local/bin/docker run --rm --network s1-verify-r1 --user 0 -v /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify:/review -w /review --entrypoint python s1-verify-r1 review.py --service http://s1-verify-svc-r1:8081 --mock http://web:8080 --expected expected-epoch0.json --out results-r1-docker-b.json --sha 9ef5e42777591712367da9ba59a7cd1710ad55d6
```

After fixing driver-only cancellation token handling, resume `--sections cancellation,corpus --out results-r1-docker-c.json`. Expected all clauses pass except original oracle value sets; rescore after documented `static_text` correction with `python3 rescore.py` (observed 69/69 and 436 units). Run `supplement.py` in the same driver container: four invalid-state failures, clock and mid-refresh checks pass.

Risk checks: same image with `--network none`, same mount/workdir, invoke `engine_review.py --out engine-r1-b.json` (49 pass). Separately invoke `--mutate budget --out budget-mutation-r1.json` and `--mutate support --out support-mutation-r1.json` (expected nonzero exits proving sensitivity). `--slow-errors --out slow-errors-r1-b.json` reproduces 11.324 s simulation.

Actual F1 reproduction:

```sh
/usr/local/bin/docker run -d --name s1-verify-fault-r1 --network s1-verify-r1 --user 0 -v /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify:/review:ro --entrypoint python s1-verify-r1 /review/fault_server.py
/usr/local/bin/docker run -d --name s1-verify-slow-svc-r1 --network s1-verify-r1 --cpus 2 --memory 3g -e PORT=8081 -e NIMBLE_API_KEY=local -e NIMBLE_BASE_URL=http://s1-verify-fault-r1:8080/nimble s1-verify-r1
/usr/local/bin/docker run --rm --network s1-verify-r1 --user 0 -v /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify:/review -w /review --entrypoint python s1-verify-r1 slow_http.py
```

No live keys, network or credentials. `slow_http.py` polls terminal state for at most 20 seconds; each HTTP request is bounded at five/ten seconds. A fresh fault container resets its call log for replay.

Before evidence commit, from kickoff checkout:

```sh
.venv/bin/python -m harness check /Users/kosesena/Desktop/dossier-factory/band-work/run-4/result --track dossier
```

Observed four expected missing human artifacts; see verdict. Evidence paths in this package are relative and contain no exports or bearer tokens.
