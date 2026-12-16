# V2-04 — intermediate register evidence and process verifier (#72)

Parent 6f3a3d0fd8dae1cd6591e6797ffbf139eebd0da5. Hypothesis: per-operation semantic features and supervised local step matching can improve the frozen #88 beam selection, beyond arithmetic consistency. Research-only; no default runtime changes, no LLM training or use.

## Method and literature
[Let's Verify Step by Step](https://arxiv.org/abs/2305.20050) / [PRM800K](https://github.com/openai/prm800k): process supervision motivates separate step labels, but our labels are NOT human-judged semantic correctness. [TAT-QA](https://aclanthology.org/2021.acl-long.254/) highlights hybrid report evidence and numerical scale. Reuse #88 exact rational executor and learned candidate generation. For each operation propagate source references, observed years, lexical anchors and explicit local dimensions through registers. Track scale words, mismatched known units in add/subtract/compare and inherited conflicts; unknown units do not prove compatibility. Ratios treated dimensionless; no unit conversion or scale normalization. Units detected from table row labels and raw percent signs only (limited coverage, no full document semantics). Different years are allowed for comparisons; year/period relevance is a soft feature. Metadata never alters numeric values.

For each candidate step, independently evaluate Fraction/boolean result, compare every intermediate nonliteral register against native trace, re-read each source span. Local label is exact aligned annotated FinQA operator, ordered literal/constant/register identities, annotated source row membership, and correct referenced dependencies. Equivalent reordered/alternative reasoning may be labeled negative; row match does not prove exact semantic provenance. This is a conservative proxy, not a general process reward model. A small 34-feature logistic classifier trains on candidate steps with deterministic full-batch L2 regularization; final version inverse-frequency class balancing. Rerank by frozen beam score + alpha*log(min step score); optional gate additionally refuses explicit unit/scale warnings. Probabilities not calibrated as correctness estimates. Alpha chosen on calibration from 0,.5,1,2,4 by correct-answer count (tie smaller alpha); gate from .1..9 requires >=20 accepted and >=75% accuracy. No external selection. No dynamic evidence retrieval implemented.

## Data and split
Frozen #88 model/weights unchanged. Reuse 581 previously exposed FinQA train calibration rows only (not model fit questions), grouped by filename hash into 388 verifier fit / 193 verifier calibration. Exact filename separation. 3193 fit step labels, 255 positive; 1757 calibration steps, 166 positive. These are not new independent FinQA quality estimates. Initial unbalanced diagnostic then balanced diagnostic motivated by all-negative calibration classifier. Fresh TAT-QA train pinned commit 870accc41953dcde885aabeb963d94aabdc0fbc3, file SHA256 2df6e722cdbaaa37efcbfb280f5c9a15be29a6ec18f618ef936fe63cc6d07c69. Remove exact normalized question overlaps with FinQA train/dev/test and prior TAT-QA dev. Sort remaining questions by SHA256 of fixed seed 20261216-stepcheck-v1 + UID; first 400 initial, next disjoint 400 balanced. Dataset train used here as evaluation only; no TAT-QA fitting. Shared reports/near-duplicates not audited. Private research, same license caveat as #88. No raw datasets or model weights committed.

## Results (December 16, 2026)
Initial unbalanced classifier predicted no positives at threshold .5 (1591/1757 accuracy equals always-negative baseline). Balanced calibration: TP 114, FP 765, FN 52, TN 826; precision 12.97%, recall 68.67%, ROC AUC .67837. Both select alpha=0 and no gate. No promotion. Balanced calibration 67/193 correct, 172 candidates, oracle 106/193 with existing candidates. No gain from learned process score on calibration.

| Diagnostic | Numeric questions | Correct selected | Correct available in beam | Numeric candidates |
|---|---:|---:|---:|---:|
| Initial external sample | 155 | 23 | not measured | 122 |
| Balanced external sample | 173 | 24 | 58 | 136 |

Because alpha=0, external baseline and selected reranker are identical. Samples are disjoint, not a paired improvement comparison. Balanced external 400 total, 291 candidates including 155 nonnumeric-gold rows unscored by numeric diagnostic; 109 refusals. 24/173 numeric correct (13.87%), oracle 58/173 (33.53%). Gold percent normalized for scoring only, other scale raw, same custom tolerance as #88, not official TAT-QA EM/F1. Oracle is hindsight with gold, not achievable accuracy. Unit warnings: zero in selected calibration/external programs, six among external alternatives; limited rule coverage cannot be presented as meaningful real-data semantic filtering.

## Checks and reproducibility
Balanced run: 6184 candidate executions (including invalid attempts), 12346 source checks and 7684 intermediate nonliteral register comparisons across fit/cal/external, excluding repeat runs. All valid traces match independent Fraction computation, external normal/UBSan traces and diagnostic counts identical. 10 controls including USD+EUR conflict propagation, unknown unit, dimensional division and valid two-step register chain. Refit weights identical in-process; full balanced feature extraction, fitting and evaluation repeated, all previously recorded metrics/weight and trace digests reproduced. No full resource or quality-matched timing benchmark. Python lab only; 34 float64 weights (272 B payload), not entire model footprint. Initial results retained; --initial reproduces its selection and external split with strengthened checks and extra diagnostic fields, not rerun in final script.

Reproduction with existing #88 private artifacts and binaries:
```sh
mkdir -p OUTPUT
curl -fL -o OUTPUT/tatqa-train.json https://raw.githubusercontent.com/NExTplusplus/TAT-QA/870accc41953dcde885aabeb963d94aabdc0fbc3/dataset_raw/tatqa_dataset_train.json
OPENBLAS_NUM_THREADS=1 python prototype/v2/stepcheck/check.py FINQA_DATA JOINT_WORK MULTISTEP_WORK OUTPUT
```
For initial variant add --initial and use a separate output directory. Original results in initial-results.json; balanced results.json includes diagnostics. VPS Python with NumPy 2.5.5, existing rational and rational-ubsan binaries. No changes to frozen checksums. No other-model comparison.

## Decision
GO for lab exact intermediate trace checking and explicit typed evidence metadata. NO-GO for learned verifier admission or default promotion. Primary bottleneck: candidate coverage plus semantic ranking (58 oracle vs 24 selected on 173 numeric questions). Next: explicit intermediate-state-conditioned evidence retrieval, relation/entity-specific binding with richer supervision; avoid optimizing on exposed TAT-QA subsets. V2-04 open, V2-07 NOT RUN, mass education NO-GO.
