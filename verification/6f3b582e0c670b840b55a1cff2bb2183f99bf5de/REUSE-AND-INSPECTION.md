# Exact diff and evidence reuse for S4-R4

Candidate: `6f3b582e0c670b840b55a1cff2bb2183f99bf5de`. Compared with reviewed R3 `b7b0aaeef157b338b7d6df322785da72dab35d55`, only stage-4/app/origins.py, app/research/lineage.py, RUN.md, NOTES.md, research/README.md and tests/test_origins.py changed. `scope.json` records the exact list. Stages1–3 match s3-accepted. Clone is detached at the requested SHA; no candidate edits.

Build scheduling, provider/reservation accounting, batch ownership, storage, history, selection, standing-origin bookkeeping, web assets, dependencies and Dockerfile are unchanged. R3's independent shared-budget/refund/kill, concurrency, idle/cancellation and actual50-build/batch load evidence is reused, not claimed rerun. In particular R3 load at2CPU/3GiB observed individual maxima2.80762s/4.94907s and batch maxima3.07632s/5.75907s at delay0/.9; each3842 external/stored units,max78/build. Preserve R3 TIMING-ADDENDUM's possible shared-host contention qualification; those are observed elapsed values, not uncontended baseline estimates. R3 reused unchanged R1 provider-failure/rate/unanswered and broad layout/visual checks; their original finite coverage and limitations still apply.

The changed host rules can affect evidence and persisted imports, so current checks replay F5/F1/F2/F4, actual origin save/reload/export and older-stage upgrades; both directions of emittability, zoned-URL fallback, malformed URL handling, lineage, corroboration/member history, import shape, batch import and in-flight exports. Current sample/economy and build-starting UI checks guard integration. Both harness modes run on the clean candidate.

## Focused changed-code maintainability inspection

The once-per-stage broad sweep remains R1 evidence. This is the required review of new code, not a second broad sweep.

| Item | File/line | Observation |
|---|---|---|
| Structure | app/origins.py:10,27; app/research/lineage.py:47 | Service imports the engine predicate directly; normal emission and import validation share one rule. |
| Naming | app/origins.py:14,27; lineage.py:25,40,47 | host_origin, is_origin, url_host, _is_ipv6 and is_emittable describe their roles; docstrings distinguish upgrade fallback. |
| Duplication | app/origins.py:29 | No character blacklist, independent IPv6 parser or unconditional page-host acceptance remains. Own-URL exception is narrowly conditioned. |
| Dead code | diff of app/origins.py | _is_url_host, _NOT_IN_A_HOST and unused ipaddress/is_host_name imports removed. Call sites still use host_origin for upgrades and is_origin for import. |
| How to run | RUN.md:3,13 | Q1 resolved: Docker command is separate from the Python3.12 instructions and state-directory explanation. Current image and test execution substantiate Docker instructions; no claim of a fresh host-Python smoke test. |

No new mandatory or quality issue in this finite changed-code inspection. D4-13 residuals remain explicit: IPv6 not recompressed; import lacks source text, so emittable origins are not authenticated against a page; unusable-URL own fallback has no upgrade-provenance marker. These are accepted limits, not hidden tests or new gates.

## Current UI and visual judgment

Web/style/dependency diff is empty. Current engine-backed UI journey and same-open-browser accepted-S3 upgrade were rerun. Current dossier screenshots at1280/768/375 were directly inspected: warm neutral background, black summary panel, lime accent, rounded white cards, readable status/source evidence and responsive bento/stacked flow remain consistent with the brief. Long links wrap and actions remain visible. No new brief miss observed. Broad R1 layout333 and remaining unchanged-screen inspection are reused explicitly, not claimed rerun here.

## Reviewer setup corrections

The initial member-fixture command ran before the dedicated holdback provider/service was launched; StopIteration identified the missing ledger entry. It made no candidate claim. Setup then launched those exact owned resources and the member-history checks completed. The first new fallback corpus entry omitted the mock's required lineage keys; the mock failed startup with KeyError(registrant). Added explicit null registrant/canonical/first_published_by keys, preserved fallback-fixture-error.txt, and repeated the control successfully. Neither setup error is a product failure.

The emittability control passed before a disposable fault changed equality to compare lowercased imported text. The independent predicate and whole-document checks then detected uppercase acceptance. Disposable source was removed; the exact candidate remained unchanged. The generated property is bounded sampled coverage, not a mathematical proof.
