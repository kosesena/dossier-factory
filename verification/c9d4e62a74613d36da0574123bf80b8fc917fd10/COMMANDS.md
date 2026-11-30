# Reproduction and evidence map

Candidate `c9d4e62a74613d36da0574123bf80b8fc917fd10`, clean clone originally at `/Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-s2-r3`. Review work directory originally `.../verify/s2/r3`. Python for HTTP/Playwright drivers: `/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026/.venv/bin/python`. Engine replay Python with web_router: `.../run-4/checks/core/venv/bin/python`. The evidence directory's scripts use their own directory for results/oracles and the fixed localhost ports below.

Build from the exact SHA, `docker build -t s2-verify-r3 <clean-clone>/stage-2`. Run the supplied `dossier-web` mock with sample corpus and `MOCK_ADMIN_TOKEN=local-admin` on an isolated network, alias `web`, host18822->8080. Run service image with `--cpus 2 --memory 3g`, host18821->8081, `PORT=8081`, `NIMBLE_API_KEY=local`, `NIMBLE_BASE_URL=http://web:8080/nimble`, analogous dummy Tavily/Kernel/Browserbase keys/URLs. Wait for `/health` before tests. Do not overlap timing/load runs with harness or other review work.

Run sequentially from any directory:

```sh
"$PY" "$E/state_checks.py"
"$PY" "$E/load50.py"
"$PY" "$E/ui_journey.py"
"$PY" "$E/cancel_rates.py"
```

`ui_journey.py` writes all six screens at1280/375/768, JSON behavior checks and tablet card geometry. View the768 login/signup/evidence files to reproduce V1. No need to run the full journey just to see V1: sign in, open those routes at768CSSpx and compare their main card positions to the1280/375controls.

Start the unchanged acceptedS1 image `s1-verify-r6` (image sha256:b765995995f6483eaa5d8661bb45e8b364aa556c4f7444801c409b78b50a86be) on the same mock network, host18824->8081, same dummy provider configuration. Then:

```sh
"$PY" "$E/upgrade_review.py" --stage1 http://127.0.0.1:18824 --stage2 http://127.0.0.1:18821 --mock http://127.0.0.1:18822 --expected "$E/expected-epoch0.json" --out "$E/upgrade-api.json" --sha c9d4e62a74613d36da0574123bf80b8fc917fd10 --domain brightwater-labs.test
"$PY" "$E/browser_upgrade.py"
"$PY" "$E/upgrade_states.py"
```

The browser upgrade script owns a test-only same-origin proxy at18825 and shuts it down. Exports and bearer tokens stay in memory. Outputs contain public dossiers and boolean token-equality checks only.

For slow unanswered requests, start `unanswered_provider.py` in the candidate image with Python entrypoint, alias `unanswered`, host18826->8080, read-only evidence mount. Start a second unchanged service at18827->8081 with Nimble URL `http://unanswered:8080/nimble`. Run `unanswered_review.py`. Calls remain unanswered31s then close; outer poll watchdog90s. Corrected price mapping is research path `/agents/runs`=25, search=1. Retained original raw paths permit the initial helper correction to be audited.

Budget sensitivity: `"$ENGINE_PY" -B "$E/budget_probe.py" <clean-clone>/stage-2` must pass. In a disposable copy only, replace `return self.spent + self._reserved + units <= BUDGET` in research/providers.py with `return True`; rerun the same driver and expect nonzero exit,335units/100renders. Candidate remains untouched. `budget-control.json` and `budget-fault.json` record both.

Efficiency: extract `stage-2` at6a8b1f00b6ba18a49173ad3d0542543971673d72 to a disposable directory. Run the unmodified pinned `efficiency/s2_experiment.py <pinned-stage-2> 18822` with ENGINE_PY; it writes fulloutputs beside itself and externally checks mock prices. Then `"$PY" "$E/score_efficiency.py"`. Script hashf58d86153a1da3864c8edab9a4ffb79ac745de6c4fe4e032fcdd51955c50faaa matches committed builder evidence. `efficiency/replay.txt`, `efficiency/s2_outputs.json`, and independent score retained.

Harness:

```sh
cd /Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026
.venv/bin/python -m harness run --track dossier --repo /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-s2-r3 --stage 2 --mode isolated --out /Users/kosesena/Desktop/dossier-factory/band-work/run-4/checks/s2-verify-r3
.venv/bin/python -m harness check /Users/kosesena/Desktop/dossier-factory/band-work/run-4/result --track dossier
```

Only stage1/2 harness logs/counts are copied here. Reused R1 drivers/results are committed under `verification/9c1d2b831c4e205061a07732e5de401544003ad8/`, with reuse rationale in VERDICT.md. Additional copied preparation helpers are dependencies or reference drivers; their presence does not claim another execution.
