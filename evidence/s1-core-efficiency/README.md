# Stage 1 efficiency experiment (core)

Source revision measured: `ea05cecadd789f4ecf75979cc29e4849f62b4063` (`stage-1/app/research/`),
the research engine merged into candidate `9ef5e42777591712367da9ba59a7cd1710ad55d6`.
Python 3.12, `webrouter` 0.17.0, `nimble-python` 1.6.0.

## SHA-256

| File | SHA-256 |
|---|---|
| `experiment.py` | `30cdb3d8ca8732b5d66cec9dfe2e68beac72e5049d7ea5b7d1be0f317d4a5578` |
| `experiment.txt` | `2d03d8707cf587075daef87b4f2115996bdcd4afc75c87cffde2e5f57f2e940f` |
| `mockserve.py` | `e2abeab22f8caf8a1dab98acdc175d0c1266cb3f760163deeda5f4fe7bc4ebfd` |

`experiment.txt` is the recorded output: for each strategy, the totals and, per company, units,
known fields, lost fields and unsupported values. Units are summed from the mock's
`/_mock/log`; the script asserts per build that they equal what `on_spend` reported.

## Configuration

Sample corpus, epoch 0, 12 companies in sorted domain order, `/_mock/reset` before each
build, no faults or weather, Nimble only, no HTTP service or fixture.

| Variant | Definition |
|---|---|
| A `fast_search` (baseline) | `fast` searches (5 units): the domain and six field queries up front, no extract, research always |
| B `all_queries` | `lite` searches (1 unit): the same seven queries up front, each unique URL extracted keeping 25 units unspent, research always |
| C `run_build` (chosen) | The committed strategy, unmodified |
| D `no_research` | C with `Gateway.research` replaced by one returning no claims |

A, B and D are functions in `experiment.py` using the measured revision's `Gateway` and
`Evidence`; A also uses its private `_call` and `_router`.

"Correct" counts known values that the evidence supports, where the evidence is every
searchable epoch-0 page of the company's corpus file (`static_text` when present, which is
what the mock serves) plus its research claims. The scorer uses the measured revision's own
`support.py`, so it is not an independent judge of correctness.

## Run

The scripts name this machine's kickoff checkout by absolute path
(`.../sf-buildathon-2026/challenges/dossier/web`). From the result repository root, with
`PY` a Python 3.12 that has `webrouter[search,extract,research]` installed:

```sh
"$PY" -B evidence/s1-core-efficiency/mockserve.py 18711 &      # stop it afterwards
SRC=$(mktemp -d)
git archive ea05cecadd789f4ecf75979cc29e4849f62b4063 stage-1 | tar -x -C "$SRC"
"$PY" -B evidence/s1-core-efficiency/experiment.py "$SRC"/stage-1
```

Always pass the source folder: without it the script imports from core's worktree.
Port 18711 is fixed in the script.

## Result

| Variant | Units | Correct fields | Lost | Units per correct field |
|---|---|---|---|---|
| A | 720 | 69 | 0 | 10.43 |
| B | 555 | 69 | 0 | 8.04 |
| **C** | **436** | **69** | **0** | **6.32** |
| D (rejected) | 211 | 61 | 8 | 3.46 |

A rerun from a clean export of the measured revision (same script, other port) gave
identical output apart from the timing column.
