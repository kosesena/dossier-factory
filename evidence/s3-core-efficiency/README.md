# Stage 3 efficiency record (core)

Search sets over the 12 sample companies at epochs 0 and 1, against the local mock, measured
on the research engine of commit `b9c2d55e0d49a197b9f10056b43b4620f5545138`
(`stage-3/app/research/`). Units are summed from the mock's call log; each build asserts
they equal what `on_spend` reported and stay at or under 80.

A **correct candidate** is a (field or executive title, value, page URL) that the browser
text of the evidence supports: the corpus `text` of every searchable and research-cited page.
The script also checks each page version's `true_from` against the page's `Effective` and
`Published` lines, and that versions hold the same candidates as fields. The scorer uses the
measured revision's own `support.py`, so it is not an independent judge.

`s3_outputs.json` holds, per variant, epoch and company: units, all seven fields with every
candidate (executive `title`, `true_from`, `published_at`, `kind`, `selected`) and every page
version. `learned_at` and `retrieved_at` are added by the service, not the engine.

## Variants

| Key | Searches | Epoch | Units | Mean | Correct (executive) | Lost | Unsupported | Wrong version dates |
|---|---|---|---|---|---|---|---|---|
| A (baseline) | stage 2's ten and three for the executive titles | 0 | 951 | 79.2 | 129 (28) | 0 | 0 | 0 |
| A (baseline) | | 1 | 951 | 79.2 | 131 (28) | 1 | 0 | 0 |
| B (**chosen**, lead decision D3-5) | stage 2's ten | 0 | 942 | 78.5 | 129 (28) | 0 | 0 | 0 |
| B (**chosen**) | | 1 | 942 | 78.5 | 131 (28) | 1 | 0 | 0 |

The text output labels B "cheaper". Both spend to the cap where there are pages enough: B
trades three searches for one more render. The one candidate lost at epoch 1, by both, is a
Brightwater Labs funding page that no search returns.

**Limits:** A's executive searches might, on another corpus, return an executive page B's
searches never do. The three searches in profile and news wording ("headquartered in",
"said CEO", "people work at") were chosen against this sample corpus.

## Configuration and commands

Companies in sorted domain order, `/_mock/reset` to the epoch before each build, no faults,
Nimble only, no HTTP service. Python 3.12, `webrouter` 0.17.0. The scripts name this
machine's kickoff checkout by absolute path. The script defines A by adding the three
executive searches to the measured revision's search list. From the result repository root,
with `PY` a Python that has `webrouter[search,extract,research]`:

```sh
"$PY" -B evidence/s3-core-efficiency/mockserve.py 18711 &      # stop it afterwards
SRC=$(mktemp -d)
git archive b9c2d55e0d49a197b9f10056b43b4620f5545138 stage-3 | tar -x -C "$SRC"
cp evidence/s3-core-efficiency/s3_experiment_final.py "$SRC"/
"$PY" -B "$SRC"/s3_experiment_final.py "$SRC"/stage-3      # writes s3_outputs.json beside the script
```

## SHA-256

```
e2abeab22f8caf8a1dab98acdc175d0c1266cb3f760163deeda5f4fe7bc4ebfd  mockserve.py
381a2da226a26e5203e5227942937f56ff264dd85532328753f68b22d23cb633  s3_experiment_final.py
8fe8ae047aaacd92fe371157e0ceef42cd8a8b79f0838dfd5e1acee7b358a136  s3_experiment_final.txt
cae9f9cac7c3c204a6aefaa4b9d01b2800b812932c33f880b8e95e8d79969b37  s3_outputs.json
```
