# Reproduce S2-R5

Candidate: `5b760f1c1bfafd804f77ca4b32861a322263be43`. Clean clone: `/Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-s2-r5`. Original driver directory: `/Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/s2/r5`. Use the kickoff `.venv/bin/python` with Playwright. Scripts resolve output and oracle paths relative to themselves.

Build `docker build -t s2-verify-r5 <clean-clone>/stage-2`. Run `dossier-web` on an isolated network with alias `web`, host port 18822 mapped to 8080, `MOCK_ADMIN_TOKEN=local-admin`, and kickoff `challenges/dossier/web/corpus/sample` mounted read-only at `/data/corpus`. Confirm authenticated `/_mock/log` returns 200; the mock has no `/health` route.

Run the candidate with 2 CPUs / 3 GiB, host port 18821 mapped to 8081, `PORT=8081`, `NIMBLE_API_KEY=local`, `NIMBLE_BASE_URL=http://web:8080/nimble`, and analogous dummy Tavily/Kernel/Browserbase configuration. Wait for service `/health` to return 200.

Run sequentially:

```sh
"$PY" "$E/layout_review.py"
"$PY" "$E/state_checks.py"
"$PY" "$E/ui_journey.py"
"$PY" "$E/browser_upgrade.py"
```

For browser upgrade, start accepted-S1 image `s1-verify-r6` at host 18824 mapped to 8081 on the same network and provider configuration. Its image ID is `sha256:b765995995f6483eaa5d8661bb45e8b364aa556c4f7444801c409b78b50a86be`. The driver owns a same-origin proxy at 18825 and shuts it down. Exports and tokens are not persisted.

The independent layout driver does not import the builder checker. It seeds three sample companies, checks eleven states at ten widths, and records coordinates and clipping. After a passing control, it serves retained `old-r3-styles.css` through browser interception. That file comes from R3 commit `c9d4e62a74613d36da0574123bf80b8fc917fd10`, path `stage-2/app/web/static/styles.css`. Candidate files remain unchanged.

The import checker includes the new J3 integer positive control and float-candidate atomic-rejection case. Reused R3 server/load/harness/efficiency commands remain in that committed evidence directory; the reuse rationale is in VERDICT.md.

Offline check before evidence commit and closure:

```sh
cd /Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026
.venv/bin/python -m harness check /Users/kosesena/Desktop/dossier-factory/band-work/run-4/result --track dossier
```
