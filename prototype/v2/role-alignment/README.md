# V2-04 | Who did what to whom? (#72)

Hypothesis: aligning participants can catch incorrect entailment under word overlap.
English CPU pilot on a VPS (AMD EPYC-Rome, 2 visible CPUs). Research only.

## Protocol

* Fit two hashed three-class heads with the [#95 trainer](../entailment/) on
  2,400 SNLI training pairs sorted by SHA256(seed + "fit" + ID).
  Seed II-role-alignment-20261216-v1. Calibrate on #95 dev 1,200.
  Add role logits to frozen sparse logits with coefficient 0, .25, .5, 1 or 2.
  Both tied at 811 for 0 and .25, so choose 0. Keep [#96](../token-encoder/)
  as a second reference (sparse + .25 context logits).
* Compare spaCy 3.8.21 en_core_web_sm 3.8.0 dependencies with
  [#80](../semantics/) predicted ARG0/1/2 (margin >= .5). Match predicate
  lemmas, breaking ties by shared role fillers then order. Use counts of
  matches, missing or displaced fillers, sense and negation differences.
  Skip graphs over 100 non-space tokens. No entity resolution.
* Reuse #96 SNLI test subset only for regression. New diagnostic family:
  [HANS, McCoy et al. 2019](https://aclanthology.org/P19-1334/),
  first 600 of 30,000 sorted by SHA256(seed + "hans" + pairID).
  No HANS fitting. Target phenomenon known and first two rows inspected.
  This is an exploratory sample, not a blind full benchmark.
  Manifest SHA256 2e1717cba4ce0b6001e01a7c72e472d203bf8ab2423ea4b7b2d2c73901bf4300.
* HANS binary accuracy maps neutral and contradiction after argmax to
  non-entailment. Separate hand-written veto blocks entailment on reciprocal
  ARG0/ARG1 overlap. It cannot establish contradiction.

## Correct answers

| Variant | SNLI /1200 | HANS /600 | Subject/object swaps /17 |
|---|---:|---:|---:|
| Sparse | 845 | 322 | 0 |
| Context blend | 857 | 322 | 0 |
| Syntax features alone | 550 | 324 | 0 |
| Predicted roles alone | 568 | 324 | 0 |
| Either baseline + syntax veto | — | 366 | 17 |
| Either baseline + predicted role veto | — | 354 | 13 |

All 44 and 32 improvements over sparse occur in lexical overlap, with
zero losses here. Each detector flags two SNLI pairs including one true
entailment. Keep the veto out of general inference. Learned blends reproduce
sparse. Next test an uncertainty-aware router on independent examples with
positive paraphrases, multiple events and ambiguous participants.

## Separate post-hoc sale probe

The learned parser omitted ARG2 for Bob selling to Alice in both tested
word orders. A narrow sell.01 probe requires seller and item agreement,
allows a unique syntactic buyer when ARG2 is absent and rejects conflicts.
Two aligned, two reversed, four unknown (missing buyer, changed item,
negation, coordination). These eight authored controls test frame alignment
only. They do not affect the table or demonstrate generalization.

## Reproduce from repository root

Use the #80 Python environment with NumPy. Set SEM, OLD and PREV to the
private #80 model directory, #95 run root including fit executable and
#96 run root including repro/nli.npz respectively. Set W to a new scratch
directory. Keep all data and weights outside Git.

```sh
set -eu
export OPENBLAS_NUM_THREADS=1
D=prototype/v2/role-alignment
mkdir -p "$W"
curl -fL https://raw.githubusercontent.com/tommccoy1/hans/7299f6f657089ce06a0f98e7e81f8d0f5b7741ce/heuristics_evaluation_set.txt -o "$W/hans.tsv"
python "$D/prepare.py" "$OLD" "$PREV" "$W"
for i in 0 300 600 900 1200 1500 1800 2100; do
  python "$D/extract.py" "$SEM" "$W" fit "$i" 300
done
for group in cal regression hans; do
  python "$D/extract.py" "$SEM" "$W" "$group" 0 1200
done
python "$D/evaluate.py" "$OLD" "$PREV" "$W"
cmp "$D/results.json" "$W/results.json"
python "$D/sale_probe.py" "$SEM"
```

[Metrics](results.json) include prediction digests and three graph controls.
Repeat HANS extraction and refit with cached SNLI reproduced HANS graphs,
both weight hashes and final metrics. [Resource log](resources.txt) covers
only repeat HANS extraction (2.91 s, peak RSS 188972 KiB), excluding training
and downstream scoring. No end-to-end speed or memory claim.
