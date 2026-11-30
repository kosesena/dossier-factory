# Stage 2 efficiency record (core)

Reading strategies over the 12 sample companies, epoch 0, measured against the local mock.
Units are summed from the mock's call log; each run asserts they equal what `on_spend`
reported and stay at or under 80. A **correct candidate** is a (field, value, page URL) that
the browser text of the evidence supports: the corpus `text` of every searchable page and of
every research-cited page (101 in all). The scorer uses the measured revision's own
`support.py`, so it is not an independent judge.

`s2_outputs.json` holds, per strategy and company, the units and the complete fields with
every candidate.

## Strategies

| Key | Reading order | Units | Mean | Correct | Lost | Unsupported |
|---|---|---|---|---|---|---|
| A (baseline) | every gathered URL in the order searches returned them | 942 | 78.5 | 88 | 13 | 0 |
| B2 (**chosen**) | every gathered URL, best first, while units last | 942 | 78.5 | 101 | 0 | 0 |
| C (not qualified) | best first, without pages whose snippet shows nothing | 708 | 59.0 | 101 | 0 | 0 |

- `at-0feeab9/`: measured at commit `0feeab93aa0e28f7047f8e85932dbb56e557e9a7`, where C was
  the committed order; A, B and C there. **B is B2**: the same order, then a variant.
- `at-6a8b1f0/`: re-measured at commit `6a8b1f00b6ba18a49173ad3d0542543971673d72`, where B2
  is the committed order; A, B2 and C there. A's per-company rows are identical in both runs.

C is cheaper by 25% and loses nothing on this corpus. It did not qualify (lead, decision 1):
it would leave unread, with units to spare, a page whose browser text alone supports a value,
so its completeness is unproven. An efficiency record, not a failure.

The searches are the domain, six field queries, and "headquartered in", "said CEO" and
"people work at". **Those last three were chosen against this sample corpus** after seven
searches lost 4 candidates. Their reach on other corpora is not shown.

## Configuration and commands

Sample corpus, companies in sorted domain order, `/_mock/reset` before each build, no faults,
Nimble only, no HTTP service. Python 3.12, `webrouter` 0.17.0. The scripts name this
machine's kickoff checkout by absolute path. From the result repository root, with `PY` a
Python that has `webrouter[search,extract,research]`:

```sh
"$PY" -B evidence/s2-core-efficiency/mockserve.py 18711 &      # stop it afterwards
SRC=$(mktemp -d)
git archive 6a8b1f00b6ba18a49173ad3d0542543971673d72 stage-2 | tar -x -C "$SRC"
cp evidence/s2-core-efficiency/at-6a8b1f0/s2_experiment.py "$SRC"/
"$PY" -B "$SRC"/s2_experiment.py "$SRC"/stage-2      # writes s2_outputs.json beside the script
```

For `at-0feeab9/` use that commit and that folder's script.

## SHA-256

```
e2abeab22f8caf8a1dab98acdc175d0c1266cb3f760163deeda5f4fe7bc4ebfd  mockserve.py
99543c43f3572eff5d15e691ae426356e3d1cddc665d637d7bb4c717f32d6710  at-0feeab9/s2_experiment.py
889c7d6fbbb3a2fbcb4fe94ab5223ed7d5a4148bfbfefdd6db016e33fffbfc1c  at-0feeab9/s2_experiment.txt
a2cc6c225db4a03644937b63c2e09dce4309e56035b7ba70fb7f235e92b34474  at-0feeab9/s2_outputs.json
f58d86153a1da3864c8edab9a4ffb79ac745de6c4fe4e032fcdd51955c50faaa  at-6a8b1f0/s2_experiment.py
160af73ebe4ed317cbb7cb8bf9d5667018b6b1c96fda0ce7fc3b41acfff53c23  at-6a8b1f0/s2_experiment.txt
05342aa1d5fdceb375b55d076b56ccba01d90e4f98d52761ba88594b717182c4  at-6a8b1f0/s2_outputs.json
```
