# Reproduce exact S1-R5

Candidate `e6420afbf84d8d8462e99a1ef9796dc244e728f4`, clean detached clone `/Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r5`. Image config `sha256:4238829dedd29cec84db5f8db9ccb653aa2912d7904dbd371546b485365e733f`. Service Python3.12/webrouter0.17.0,CPU2/memory3GiB,PORT8081. Internal Docker network and local dummy provider key only. Timing-sensitive runs are serialized, with no load or harness run overlapping them.

```sh
git clone --no-hardlinks /Users/kosesena/Desktop/dossier-factory/band-work/run-4/result /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r5
git -C /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r5 checkout --detach e6420afbf84d8d8462e99a1ef9796dc244e728f4
/usr/local/bin/docker build -t s1-verify-r5 /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r5/stage-1
/usr/local/bin/docker network create --internal s1-verify-r5
/usr/local/bin/docker run -d --name s1-verify-controlled-r5 --network s1-verify-r5 --user 0 -v /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/r5:/review:ro --entrypoint python s1-verify-r5 /review/controlled_provider.py
/usr/local/bin/docker run -d --name s1-verify-controlled-svc-r5 --network s1-verify-r5 --cpus 2 --memory 3g -e PORT=8081 -e NIMBLE_API_KEY=local -e NIMBLE_BASE_URL=http://s1-verify-controlled-r5:8080/nimble s1-verify-r5
/usr/local/bin/docker run --rm --network s1-verify-r5 --user 0 -v /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/r5:/review -w /review --entrypoint python s1-verify-r5 controlled_http.py
```

The driver mount may instead point at this committed evidence directory. Using the same driver command, invoke sequentially `independent_texts.py` then `linebreaks.py`. Expected all32 main cases pass under final D10; P3/P5 and controls pass. In linebreaks.py,299-character sentence+CR should retain CEO but does not; CRLF positive retains it. Previous LF-positive and exact300-no-boundary negative are in controlled_http.py. All case polls bounded30s. Field/citation evidence and external spend are saved.

To confirm CR survives the SDK, run `sdk_linebreak.py` with the same driver command plus `-e NIMBLE_API_KEY=local -e NIMBLE_BASE_URL=http://s1-verify-controlled-r5:8080/nimble`. It configures just the diagnostic provider and records result.content, ending and length. This is a diagnostic SDK call, not a dossier build; it occurs after saved scenario measurements.

Research-rule sensitivity: first the actual P5 control above passes. Then start a disposable same-image service:

```sh
/usr/local/bin/docker run -d --name s1-verify-research-fault-r5 --network s1-verify-r5 --cpus 2 --memory 3g -e PORT=8081 -e NIMBLE_API_KEY=local -e NIMBLE_BASE_URL=http://s1-verify-controlled-r5:8080/nimble -v /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/r5:/review:ro --entrypoint python s1-verify-r5 /review/research_fault_service.py
```

Run `research_fault.py` with the driver command. The wrapper replaces only Evidence._header_only in memory with the obsolete extracted-prose confirmation rule. Expected fault: funding unknown rather than12000000; the independent check fails. Candidate files remain untouched. This is deliberately broken behavior, not a failure of the candidate.

After controlled/fault checks finish, `python3 run_regressions.py` on the host creates the separately named local sample/fault provider and candidate service containers, runs F1 all500,50builds at0/.9s and12company sample in sequence, and saves output. It uses the prebuilt `df-dossier-mockweb` image from the kickoff harness and read-only sample corpus. This script has180s external limits for each driver. The load raw log remains local; committed summary retains checks, per-domain timing/fields and price counts.

Only after that script completes, from `/Users/kosesena/Desktop/dossier-factory/sf-buildathon-2026`:

```sh
.venv/bin/python -m harness run --track dossier --repo /Users/kosesena/Desktop/dossier-factory/band-work/run-4/verify/candidate-r5 --stage 1 --mode isolated --out /Users/kosesena/Desktop/dossier-factory/band-work/run-4/checks/s1-verify-r5
.venv/bin/python -m harness check /Users/kosesena/Desktop/dossier-factory/band-work/run-4/result --track dossier
```

Only stage1 log/counts are inspected and copied; no later-stage specification or log opened. Clean up the seven specifically owned containers s1-verify-{controlled,controlled-svc,research-fault,web,svc,fault,slow-svc}-r5, then network s1-verify-r5. No live requests, full exports or tokens saved. Do not remove other seats' resources.
