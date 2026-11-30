# Reproduction commands and conditions

Exact candidate `9c1d2b831c4e205061a07732e5de401544003ad8`; Python with standard library suffices for HTTP drivers. Commands below assume this evidence directory is copied to a writable working directory (`E`) so result files do not modify a committed checkout. `SRC` is a clean checkout at the exact candidate; `KICKOFF` is the supplied kickoff repository. Shell variable values are local paths, not credentials.

```sh
git clone /Users/kosesena/Desktop/dossier-factory/band-work/run-4/result "$SRC"
git -C "$SRC" checkout --detach 9c1d2b831c4e205061a07732e5de401544003ad8
git -C "$SRC" diff a20e6fafc265b91862675e2b3ca908c47de09d6e --stat -- stage-1
docker build -t s2-verify-r1 "$SRC/stage-2"
docker network create s2-verify-r1-net
docker run -d --name s2-verify-r1-web --network s2-verify-r1-net --network-alias web -p 127.0.0.1:18822:8080 -e MOCK_ADMIN_TOKEN=local-admin -v "$KICKOFF/challenges/dossier/web/corpus/sample:/data/corpus:ro" dossier-web
docker run -d --name s2-verify-r1-audit --network s2-verify-r1-net --network-alias audit -p 127.0.0.1:18823:8080 -v "$E:/review:ro" --entrypoint python s2-verify-r1 /review/audit_proxy.py
docker run -d --name s2-verify-r1-svc --network s2-verify-r1-net --cpus 2 --memory 3g -p 127.0.0.1:18821:8081 -e PORT=8081 -e NIMBLE_API_KEY=local -e NIMBLE_BASE_URL=http://audit:8080/nimble -e TAVILY_API_KEY=local -e TAVILY_BASE_URL=http://audit:8080/tavily -e KERNEL_API_KEY=local -e KERNEL_BASE_URL=http://audit:8080/kernel -e BROWSERBASE_API_KEY=local -e BROWSERBASE_BASE_URL=http://audit:8080/browserbase s2-verify-r1
curl -fsS http://127.0.0.1:18821/health
curl -fsS http://127.0.0.1:18822/_mock/health
python "$E/state_checks.py"
```

Run only after both health endpoints answer. `state_checks.py` uses these fixed local ports; expected duplicate rejection and atomicity fail on this candidate (HTTP204). It contains no product imports. All state exports/tokens remain in memory.

Full HTTP driver command, executed separately with the following `(expected,out,sections)` tuples: `(expected-epoch0.json,epoch0.json,corpus)`, `(expected-epoch1.json,epoch1.json,corpus)`, `(expected-epoch0.json,rates.json,rate_limits)`, `(expected-epoch0.json,api.json,api,idempotency,concurrency,export_import,cancellation)`.

```sh
python "$E/api_review.py" --service http://127.0.0.1:18821 --mock http://127.0.0.1:18822 --audit http://127.0.0.1:18823 --expected "$E/expected-epoch0.json" --out "$E/epoch0.json" --sha 9c1d2b831c4e205061a07732e5de401544003ad8 --sections corpus
```

For the controlled run: `python "$E/make_controlled.py"`, stop/remove only `s2-verify-r1-web`, then recreate the same mock command using `-v "$E/combined-corpus:/data/corpus:ro"`. Wait for mock health and run the driver with `expected-combined.json`, output `controlled.json`, section `corpus`. Mock reset and test reset occur for every company; corpus counts/costs include unrelated pages returned by the combined controlled corpus, rather than assuming one-page costs. Bounds are fixed; no live provider requests.

```sh
docker rm -f s2-verify-r1-svc s2-verify-r1-audit s2-verify-r1-web
docker network rm s2-verify-r1-net
cd "$KICKOFF"
.venv/bin/python -m harness check /Users/kosesena/Desktop/dossier-factory/band-work/run-4/result --track dossier
```

No harness run command was executed for this withdrawn review. Build log, raw JSON and concise command outputs are committed. Candidate checks and selected/refused controls derive from `plan.md`, `selection_oracle.py` and `support_oracle.py`; the complete sample corpus remains in the supplied kickoff checkout, with hashes frozen in expected JSONs.
