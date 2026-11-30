# S4-R1 independent evidence

Candidate c5f409a582b17aa3c9957c5e00a7b0e40a66a16a; verdict and full conditions in VERDICT.md. This is completed execution evidence. PREPARATION.md preserves the earlier preimplementation preparation record; its future-tense statements describe that earlier time.

## Reproduction environment

All paths are within /Users/kosesena/Desktop/dossier-factory/band-work/run-4/. Original working directory: verify/s4/r1. Drivers use that location, reviewer services19021–19073 and the exact clone verify/candidate-s4-r1. To reproduce later, restore this evidence directory's contents into a fresh copy at that working location (archive previous output first), recreate the clean exact-SHA clone, and use new empty service state. No script is safe against production or another agent's instance: the drivers reset/import their own services. Containers are removed after this review; image s4-verify-r1 is the reviewed build. Use only dummy local provider credentials and local mock.

```sh
cd /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/s4/r1
python3 repro_setup.py /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-s4-r1/stage-4
python3 import_origin.py
python3 import_batch.py
```

Setup creates only exact named reviewer resources; refuses collisions rather than removing other resources. It builds the clean candidate, launches the four mock corpora, audit proxy and constrained services. The Docker mock image dossier-web is built from the kickoff challenges/dossier/web. Corpora standing/lineage/scope/member fixtures are included. The sample corpus is the kickoff sample, with hashes in preparation-results.json.

## Other executed commands

Run sequentially because services/mock state are reset. The `standing_review.py` and `batch_review.py` flags are listed by their parsers. Actual commands for the primary standing run:

```sh
python3 standing_review.py --service http://127.0.0.1:19021 --mock http://127.0.0.1:19022 --expected expected-standing.json --out standing.json --sha c5f409a582b17aa3c9957c5e00a7b0e40a66a16a
python3 batch_review.py --service http://127.0.0.1:19031 --mock http://127.0.0.1:19032 --expected expected-epoch0.json --out batches.json --sha c5f409a582b17aa3c9957c5e00a7b0e40a66a16a
python3 controlled_review.py
python3 import_matrix.py
python3 batch_edges.py
python3 failure_matrix.py
python3 batch_concurrency.py
python3 load50.py
python3 extra_setup.py
python3 batch_restart.py
python3 upgrade_review.py
python3 export_controls.py
python3 holdback_setup.py
python3 member_fixture.py
# Restart only this run's holdbackweb container after adding member-lab corpus.
python3 standing_review.py --service http://127.0.0.1:19071 --mock http://127.0.0.1:19072 --expected expected-members.json --out members.json --sha c5f409a582b17aa3c9957c5e00a7b0e40a66a16a
python3 idle_cancel.py
python3 unanswered_setup.py
python3 unanswered_review.py
python3 origin_fault.py
python3 budget_fault.py
```

extra_setup.py expects the accepted earlier-stage reviewer images s1-verify-r6, s2-verify-r5, s3-verify-r3, built from their exact accepted candidates. Tests use exports/tokens only in memory. Complete source and response-field measurements are stored, not full private exports.

Browser and engine scripts require installed Playwright/WebRouter dependencies. Executed with `/Users/kosesena/Desktop/dossier-factory/band-work/run-4/checks/core/venv/bin/python -B` (dependency environment only): ui_journey.py, layout_review.py, browser_upgrade.py, efficiency_review.py. Browser flows use current Stage4 engine. Pure checks run in s4-verify-r1 with candidate mounted read-only, /review mounted to this directory and network disabled: `python pure_rules.py /candidate --out pure-rules.json`, `python budget_rules.py /candidate --out budget-rules.json`. See fault drivers for exact Docker commands.

sample_review.py takes --service19031 --mock19032 --audit19033 (each full localhost URL), --expected expected-epoch0.json or expected-epoch1.json, --out corresponding result and --sha full SHA; its --sections selects corpus or rates. Script source fixes epoch expectations and external-cost scoring. efficiency_rescore.py corrects only timestamp-spelling comparison on the recorded variant runs, no new provider calls. variant-replay.json is a separate pinned-config replay; efficiency.json is the independently scored full measurement.

## Harness and supplied tests

From kickoff checkout with its .venv Python:

```sh
python -m harness run --track dossier --repo /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-s4-r1 --stage 4 --mode isolated --out /Users/kosesena/Desktop/dossier-factory/band-work/run-4/checks/s4-verify-r1
python -m harness run --track dossier --repo /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-s4-r1 --all --mode isolated --out /Users/kosesena/Desktop/dossier-factory/band-work/run-4/checks/s4-verify-all-r1
```

Supplied33 tests: `docker run --rm --network none -v <clean-clone>/stage-4:/candidate:ro -w /candidate s4-verify-r1 python -B -m unittest discover -s tests`. Both harness jobs ran serially. Report/count JSON and console logs are included; unexpected next-stage probes of earlier folders inside --all are overshoot checks, not failed claims.

## Evidence map

- F1/F2: import-origin/import-batch JSON + scripts, exact positive controls and actual changed public fields.
- Full check counts: assertion-summary.json; UI rows in respective screenshot folders; harness/ contains reports/counts.
- Public load and candidate measurements: load50, sample-epoch*, efficiency, upgrades, standing, members, batch-* JSON. No tokens/private exports saved.
- Visual and maintainability: VISUAL.md, MAINTAINABILITY.md, screens/, layout-screens/, upgrade-screens/.
- Deliberate faults: fault-sensitivity.json and budget-fault-sensitivity.json; explicit passing controls first, faulty copies then removed.
- REVIEWER-NOTES.md separates corrections, coverage notes and limitations. Large duplicate initial efficiency output stays outside the repo; its hash/count summary is committed, while the final full measurements are included.
- cleanup.json records only exact owned resource removals. SHA256SUMS.json inventories committed evidence files except itself.
