# V2-04 — learned joint financial operand binding

Refs #72; parent 79eeca128c7eec5daa00b3723739fdc62f833b25. Research-only, no change to default runtime or global knowledge. Hypothesis: jointly ranking ordered operand pairs improves binding beyond independent selection. FinQA explicitly uses programs over text and financial tables ([benchmark](https://finqasite.github.io/)). This is a restricted one-binary-operation pipeline, not general question decomposition or a full FinQA solver.

## Data and method
Reuse #86 pinned FinQA train/dev, fit/calibration partitions, frozen operation and operand classifiers (inputs.sha256). New official test.json at same revision 0f16e2867befa6840783e58be38c9efb9229d742, SHA256 831dbfb2e785dbc227f895ce3f24046433467aec67b09db2bd6ac7692a8a30dc, 1147 rows. Test never previously scored in project. No file-name or ID intersection with fit/cal/dev; normalized question-text intersections 8/0/2 respectively. Repeated questions may be different financial reports; near duplicates unassessed. Test labels used only for scoring/diagnostics after frozen selection; do not tune on test. Source data rights as #86, no raw corpus redistribution.
Train on 2702 supported fit questions, 46649 ordered-pair rows, 2978 positives. Positive operands must match both gold numeric values and annotated source rows. Retain up to 4 positive occurrences per role; sample hard negatives from top10 independent occurrence ranks per role (negative value pairs differ from gold ordered values). Fixed per-block random seeds 2026121618..21, four blocks by train index modulo 4. Learn additive hashed pair features: same span/value/row/column, row label/header overlap, period matches and relative order, percentage compatibility, source type, magnitude and question cues, conditioned on operation. Features are approximate correlations, not verified period/unit semantics. Same C++ AdaGrad trainer, 32768 x 2 float32 weights, six epochs, seed 2026121521. At inference score up to 100 ordered pairs (top10 occurrences each), group identical ordered numeric pairs, reject division by zero, combine independent logits and pair score. May reuse equal values when valid; no hard prohibition in learned mode. Existing #86 typed executor unchanged, rational reconstruction in Python. No gold at prediction time. No external model.

Calibration only: compare frozen independent baseline, distinct-span heuristic, learned weights .5,1,2. Select max correct then min wrong; chosen 2.0. Gate requires >=20 accepted and >=75% precision on finite operation/pair-margin grid; none pass. Margins not calibrated probabilities. Do not deploy.
| Calibration (581 total) | Correct | Wrong | Refused | Exact program |
|---|---:|---:|---:|---:|
| Independent |36|235|310|35|
| Distinct span |63|208|310|59|
| Joint .5 |83|188|310|78|
| Joint 1 |85|186|310|80|
| Joint 2 |88|183|310|80|

## New official test
All 1147 rows included; 596 gold single-op targets supported by restricted grammar. Same custom numeric tolerance and yes/no metric as #86; separate five-decimal numeric/boolean diagnostic yields same counts here, not official FinQA scorer execution or symbolic program accuracy. Exact program diagnostic requires same op and ordered numeric values.
| Test metric | Independent | Joint 2 |
|---|---:|---:|
| Correct candidates |94|186|
| Wrong candidates |457|365|
| Refused |596|596|
| Exact program |85|180|
| Same operand values |375|6|
All-question accuracy 8.20% -> 16.22%; accepted precision 17.06% -> 33.76% at identical 551 candidate count. 106 paired gains, 14 paired losses. Excluding 8 train-normalized question overlaps: 93 -> 184 correct of 1139, both 547 candidates. Same-value frequency reduction is not intrinsically correctness; learned mode still permits legitimate repeats, no guarantee of semantic validity. Test only compares frozen previous pipeline and selected joint variant; distinct-span heuristic evaluated on calibration only. No official scorer, external model comparison, reliable automatic answers or general reasoning claim.

## Reproduction and tests
4826 native executions across five calibration and two test configurations, 4914 independent numeric-source offset/conversion and arithmetic checks (repeated configurations, not unique questions). Reproduced all four feature blocks, concatenated feature file, weights, calibration selection/records and test records byte-identically. Test replay with existing #85 UBSan executor identical. No new native code or separate new native unit-test count; prior executor controls remain. Initial connection initialization conflict recovered. Consolidated script not run end-to-end in one invocation; stages verified individually.
Python 3.14.4, NumPy 2.5.5, GCC 15.2, existing #86/#85 dependencies. Additional learned weights 262144 B; all three heads 1310720 B, excludes data, code and executor. Test process peak RSS 89744 KiB, wall 14.00 s includes both methods, source parsing, native subprocess and scoring, not simultaneous whole-system RSS or per-request latency. No speed superiority claim.
Download pinned test.json alongside #86 inputs:
```sh
curl -fL -o test.json https://raw.githubusercontent.com/czyssrs/FinQA/0f16e2867befa6840783e58be38c9efb9229d742/dataset/test.json
bash prototype/v2/joint-finqa/run.sh PYTHON DATA FINQA_WORK OUTPUT
```
Absolute paths, fresh output, pinned original weights. Source and artifact hashes, compact score codes and reports in repo; private predictions and data in VPS ii-v2-joint-finqa-20261216.

## Decision
GO for joint operand binding as research; gate FAIL, no automatic answer promotion or default runtime integration. The independent collapse was real and joint supervision provides a meaningful improvement at fixed coverage. Next expand beyond single binary operations with explicit multi-step references and typed unit/period grounding, measuring operation structure, operand binding and full execution separately. Use fresh independent evaluation data; avoid further tuning on exposed test. V2-04 remains open; V2-07 external-model comparisons NOT RUN. Mass education/public release NO-GO.
