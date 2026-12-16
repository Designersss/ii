# V2-04 | Selective routing of NLI experts (#72)

Hypothesis: route inexpensive text judgments to a compact context encoder
only when necessary, and optionally consult a predicate-role graph before
accepting entailment. Abstain when reliability is insufficient. Inspired
by risk-coverage evaluation in [SelectiveNet](https://proceedings.mlr.press/v97/geifman19a.html)
and [The Art of Abstention](https://aclanthology.org/2021.acl-long.84/).
This implements threshold selection, not those neural training methods.

## Frozen protocol

* #95 sparse logits, #96 context logits (blend coefficient .25), #97
  syntax swap diagnostic with unchanged weights and parser. Every candidate
  uses the same evidence. The HANS binary mapping follows #97 (argmax
  neutral/contradiction maps to non-entailment). Its confidence is the
  absolute entailment-vs-best-other logit difference. For SNLI use top-two
  margin. Scores are not calibrated probabilities.
* Calibration: #95 SNLI dev 1200, #97 previously exposed HANS 600.
  Holdout: new SNLI test 1200, HANS 2400 sorted by SHA256 of seed + family
  + row ID. Exclude normalized premise matches to used SNLI fit/dev/
  #96 test, and to #97 HANS cal respectively. Original public corpus bytes
  pinned in prepare.py. Seed II-selective-role-routing-20261216-v1.
  Manifest SHA256 e545cb55492cb8a2479bd3026b9fbd9282d97e82afd173e6396f79d57a7f8555.
  Eligible pools 6698 and 29396. New examples, same corpus families;
  no independent new-domain claim. GLUE diagnostic attempted but
  download unavailable in this run.
* Grid fixed in router.py: route by sparse confidence to context encoder;
  optional syntax parse on would-be accepted entailment, either only when
  hypothesis content is a subset of premise content or on all such
  entailments. On reciprocal ARG0/ARG1 swap abstain. Require >=75%
  precision on calibration and >=20% coverage (at least 30). Select maximum
  correct, then coverage, then fewer parses and context calls.
  If no eligible route, refuse all. Report unconditional baselines
  and a forced binary veto separately. No parameters fit on holdout.
* Multi-verb slice uses >=2 VERB predicates in the premise's spaCy parse,
  an imperfect proxy for multiple events. Precomputation parses all rows
  offline for ablation and slice assignment, while online replay calls only
  the chosen experts. No added data or model weights committed.

## Results

| SNLI 1200 | Accepted | Correct | Wrong | Precision | Context calls | Parse calls |
|---|---:|---:|---:|---:|---:|---:|
| Sparse all | 1200 | 844 | 356 | 70.33% | 0 | 0 |
| Context all | 1200 | 853 | 347 | 71.08% | 1200 | 0 |
| Sparse selected | 830 | 660 | 170 | 79.52% | 0 | 0 |
| Context selected | 932 | 729 | 203 | 78.22% | 1200 | 0 |
| Full guard selected | 932 | 729 | 203 | 78.22% | 1200 | 348 |
| Router selected | 977 | 747 | 230 | 76.46% | 370 | 0 |

Router uses context only when sparse margin < .5; final reject threshold .5.
It reduces context calls 69.17%, with 45 more accepted outputs, 18 more
correct and 27 more wrong versus context-selected. It does not choose the
graph expert on this calibration objective. On 571 multi-verb premises
router 359/471 accepted (76.22%), context-selected 349/445 (78.43%).
These are NLI labels, not evidence that the model composes event chains.

HANS: both ungated baselines 1215/2400; guard abstains on 194 pairs,
1215/2206 accepted; forced binary veto 1409/2400. On 84 subject/object
swap pairs both baselines 0/84, forced veto 84/84. No calibrated variant
satisfies the acceptance criterion. Selected policy is reject-all for HANS
(0 coverage). In particular HANS confidence does not reliably predict
correctness. Do not select policies using corpus identity in general
inference; this is a per-task/domain calibration experiment.

## Reproduce

Use the #80/95/96/97 private roots SEM, OLD, PREV and ROLE; W is a new
scratch directory. Use #95 DuckDB environment for prepare, #80 Python
environment for inference (NumPy, spaCy 3.8.21, en_core_web_sm 3.8.0).
CPU AMD EPYC-Rome, 2 visible CPUs, OPENBLAS_NUM_THREADS=1.

```sh
set -eu
D=prototype/v2/selective-routing
"$DATA_PY" "$D/prepare.py" "$OLD" "$PREV" "$ROLE" "$W"
export OPENBLAS_NUM_THREADS=1
"$PY" "$D/router.py" "$OLD" "$PREV" "$SEM" "$W"
cmp "$D/results.json" "$W/results.json"
"$PY" "$D/bench.py" "$OLD" "$PREV" "$SEM" "$W"
```

[Results](results.json) contain heldout slices, selection and prediction
digests. [Latency](latency.json) measures two serial resident inference
passes over the first 120 manifest rows per family with 8 warmups, all
experts loaded, including feature construction and selected expert calls.
Scalar route calls all match the batch candidate predictions. SNLI selected
router median .208 ms vs context-selected .506 ms; p95 .600 vs .665 ms.
Different coverage/precision, so no quality-matched speed claim.
No public deployment, default integration or external comparison.

At matched coverage (post-hoc descriptive ranking by margin, stable
manifest ties; not a deployed threshold), SNLI 900 accepted: sparse
702 correct, context 709, router 705. Four fewer correct than context and
830 fewer context calls. No claim of statistical noninferiority. On this
sample the router is a quality/resource tradeoff.

Six route controls (including no eligible policy), all scalar vs batch
route checks and two evaluation passes: original selection, heldout
results and digests byte-equivalent at the record level. The second pass
adds the reject-all rows and coverage diagnostic only. Full evaluation
elapsed 20.48 s, peak RSS 218632 KiB; serial replay elapsed 5.88 s, peak
RSS 197008 KiB; both include initialization and every loaded expert.
See [resources](resources.txt) and [serial resources](bench-resources.txt).
No end-to-end system or memory reduction claim.

Next: improve independent-domain uncertainty and event composition
grounding before integrating into the general cycle. V2-07 NOT RUN;
mass education NO-GO.
