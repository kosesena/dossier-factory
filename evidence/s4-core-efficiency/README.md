# Stage 4 efficiency record (core)

Measured against the local mock on the research engine of commit
`0a013c5a780d6076edc24b4977c2a898fe8d1b0a` (`stage-4/app/research/`). Engine only, no HTTP
service, Nimble only, no faults. Units are summed from the mock's call log; each build
asserts that they equal what `on_spend` reported and stay at or under 80.

**Scoring.** A correct field is a field whose value is the corpus key's stage-4 expected
value (an accepted alternative, or the expected member list). Six of the 12 sample
companies have such values. Candidates are compared with the baseline's as
(title, value, page URL, origin); the baseline is not an independent judge of itself.

## Single builds: 12 companies, epochs 0 and 1 (`s4_variant.py`)

| Variant | Units, 24 builds | Mean | Correct, of 96 | Units per correct field | Candidates | Lost | Field differences |
|---|---|---|---|---|---|---|---|
| A (baseline, **chosen**) | 1832 | 76.3 | 96 | 9.44 | 308 | 0 | 0 |
| B skip pages whose whole snippet shows nothing | 1490 | 62.1 | 96 | 7.09 | 308 | 0 | 0 |
| C A without the three wording searches | 1796 | 74.8 | 96 | 9.06 | 301 | 7 | 6 (origins and corroboration) |
| D B without the three wording searches | 1391 | 58.0 | 96 | 6.66 | 301 | 7 | 6 |

Units per correct field divide the units of the six keyed companies' builds by their
correct fields.

- **B does not qualify** although it changed nothing here. Its completion rule would be
  "a page whose snippet shows the whole served text, with no statement in it, holds none".
  `s4_hidden.py` refutes that on the sample: `ferncliff-foods.test/team` is served as 208
  characters with no sign of hidden text, and only the browser shows its chief executive.
  B still reads it because it is on the company's own host; the same page elsewhere would
  be skipped with units left to read it.
- **C and D do not qualify:** seven candidates are lost and two fields stop being
  corroborated.

`s4_variant_outputs.json` holds, per variant, epoch and company: units, every paid call
(method, cost, status, query or URLs) from the mock's log, all eight fields with value,
status, `true_from`, origins, corroboration and every candidate (origin, kind, title,
`selected`, `published_at`, `true_from`), and every page version. `learned_at`,
`retrieved_at` and `corroborated_since` are added by the service, not the engine.

## Batches: a share per build (lead decision D4-9)

Six keyed companies at once, epoch 0, against one pool that closes at the first call it
cannot pay (D4-7). 47 fields have an expected value to find. `s4_batch.py` simulates the
service's pool; it is not the service.

| Batch budget | 120 | 180 | 240 | 300 | 360 | 420 | 480 |
|---|---|---|---|---|---|---|---|
| Every build given 80: correct | 0 | 0 | 8 | 20 | 31 | 44 | 47 |
| Every build given 80: units | 105 | 175 | 240 | 300 | 360 | 420 | 453 |
| **Even share (chosen): correct** | **37** | **43** | **43** | **43** | **47** | **47** | **47** |
| Even share: units | 117 | 153 | 225 | 276 | 339 | 393 | 453 |

At 120 with shares, one field is known with a value other than the expected one: only
older evidence was reached. `s4_sweep.py` varies the share from which a build makes the
research run (47, 60, 70, never under 80); 60 found at least as many correct fields as each
other threshold at every budget tried. (`s4_batch.txt` has more budgets.)

**Limits.** The threshold of 60, one search per four units under 80, and the three searches
in profile and news wording were chosen against this sample corpus. Under a share of 60,
pages that only a research run reaches are not looked for: the caller's budget binds. A
build that ends under its share leaves the rest unused, since builds of a batch start
together. Kernel sessions (1 unit per page load) were not measured again at this stage.

## Commands

Python 3.12 with `webrouter` 0.17.0. The scripts name this machine's kickoff checkout by
absolute path. From the result repository root, with `PY` such a Python:

```sh
V=evidence/s4-core-efficiency
"$PY" -B $V/mockserve.py 18711 &      # stop it afterwards
SRC=$(mktemp -d)
git archive 0a013c5a780d6076edc24b4977c2a898fe8d1b0a stage-4 | tar -x -C "$SRC"
"$PY" -B $V/s4_variant.py "$SRC"/stage-4 18711 $V/s4_variant_outputs.json > $V/s4_variant.txt
{ "$PY" -B $V/s4_batch.py "$SRC"/stage-4 18711 latched
  "$PY" -B $V/s4_batch.py "$SRC"/stage-4 18711 shares; } > $V/s4_batch.txt
"$PY" -B $V/s4_sweep.py "$SRC"/stage-4 18711 47 60 70 81 > $V/s4_sweep.txt
"$PY" -B $V/s4_hidden.py "$SRC"/stage-4 > $V/s4_hidden.txt
```

In `s4_batch.txt`, `latched` is "every build given 80".

## SHA-256

```
e2abeab22f8caf8a1dab98acdc175d0c1266cb3f760163deeda5f4fe7bc4ebfd  mockserve.py
88200a61c45691789f39b9ab3db0b43c2dea2727ba9783abbc76c42b2096e29d  s4_batch.py
5efe6fea6a728f68399cd716d80abc4ae36a50dffaa5174540b4daf3f71f4185  s4_batch.txt
6758f268ef97a3147a7bd4f93e3a682bb65dafe4182f97c67151f0acbd0e0de6  s4_economy.py
019acd3946bbf864eee79d76e9a9e8a2b699cd50341b3301eb18adbe706730e5  s4_hidden.py
9aa257d30f506c2369a99510e82e1273648ac3d85f07e95e492a56a367bc708f  s4_hidden.txt
ef5ef6c3a374185a8799d6dc774de572fef536c6df26d2a8b57e0424cdcccf95  s4_sweep.py
f60ea0baac9c24b2fb57b128841d892a2fa9dd6097c784f878c6ed5cfc2ed09b  s4_sweep.txt
92467b5116bc7f64e7d831e96a85de795ef43528cd671a446797166ea242c563  s4_variant.py
4d88c581527a8ac237c65677da4a5e6a1530751b8730f8a0f1527630b69bb307  s4_variant.txt
e881fc9de79040e792b1cb216d6435d58d7075a2e22fbc501c5fd9992f7c3be5  s4_variant_outputs.json
```
