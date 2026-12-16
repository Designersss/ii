# V2-04 — compact train-from-scratch context and token interaction encoder (#72)

Parent 288a0b96615188d877fa85b41f09dc09a5f42829. Hypothesis: learned local context and soft cross-text alignment can add information beyond #95's sparse lexical relation model. Research precedents: [Parikh et al., Decomposable Attention (EMNLP 2016)](https://aclanthology.org/D16-1244/) and [Clark et al., BoolQ (NAACL 2019)](https://aclanthology.org/N19-1300/). Inspired by attend/compare/aggregate and entailment transfer, not reproducing their full networks. No pretrained embeddings, neural weights, LLM or framework other than NumPy.

## Architecture and training
8192 hashed word buckets incl padding (collisions possible; not a learned vocabulary), 24-dimensional learned embeddings, maximum28 tokens per sequence, shared trainable three-token left/current/right contextual projection with tanh. Masked cross-text dot-product attention in both directions plus fixed 1.5 same-ID bias (hash collisions not semantic equivalence); aligned comparison [h, a, h-a, h*a], shared trainable nonlinear comparison, masked mean pooling, task head. All gradient equations explicit, end-to-end Adam, seed2026121631, permutation seed2026121632, batch96, float32 arrays; seven finite-difference gradient checks across every parameter group, one padding invariance check. Fixed sequence truncation, local context only; not full-document understanding, universal semantic representation, explicit predicate/argument grounding or formal reasoning. BoolQ uses same lexical best-sentence selector as #95 (first28 tokens after selection), no gold evidence.

Same private #95 fit/cal: SNLI 30000/1200, BoolQ8234/1193. NLI four epochs lr.003; BoolQ six lr.002 from scratch and with shared NLI embeddings/context/comparison weights, new binary head, full fine-tune. Observed overfitting in BoolQ (final train loss .114/.125, cal703/733 vs first epoch785/779). Before fresh scoring, retained first-epoch checkpoints by deterministic rerun; compare them and final heads. All three original final weights and epoch histories reproduced exactly. Blend frozen #95 sparse logits with neural logits times alpha in {.25,.5,1,2}; include alpha0, select maximum reused cal exact, tie smaller alpha then model name. SNLI selects .25*neural, BoolQ 1*transfer-early. Fixed margin gate grid identical to #95, max coverage with >=75% precision and >=30 accepted. No probability calibration. No tuning on fresh labels. Additional sparse-only gate comparison after first scoring uses same fixed rule on calibration, not heldout thresholds, and does not change predictions/selection.

## Fresh samples
Same pinned HF parquet inputs from #95; new SNLI official test parquet SHA256 4696deda851c4d2385f26b58f2e13f9ed9f08ea7b42a3f4c2b97a9d08448878c (CC BY-SA 4.0); sample1200 valid test rows from9815 after exact normalized premise exclusion against fit/cal. BoolQ validation600 from1602 eligible, exclude exact normalized passage or question matches to all #95 fit/cal/holdout and first100 #94 rows. Seed II-token-encoder-20261216-v1; sort hash of seed/task/file row index; private manifest SHA256 e431b5b5f50ebbc05ad76ba8625233aa6a9161ea7e72ce22b8c58ba94b9390d2 generated before training/scoring. BoolQ CC BY-SA 3.0. No exact matching inputs across corresponding prior and fresh subsets under stated exclusion; near duplicates and cross-corpus overlap not audited. Public subsets, not hidden test or full official scores. No raw texts or model bytes committed.

## Results
| SNLI fresh1200 | Correct | Wrong |
|---|---:|---:|
| Frozen sparse |845|355|
| Context encoder alone |779|421|
| Calibration-selected blend |857|343|

| BoolQ fresh600 | Correct | Wrong |
|---|---:|---:|
| Frozen sparse |395|205|
| Direct final |368|232|
| Direct first epoch |397|203|
| Transfer final |374|226|
| Transfer first epoch |388|212|
| Calibration-selected blend |397|203|

All unfiltered rows answered. Calibration SNLI sparse/neural/blend811/771/833; BoolQ sparse/blend796/810. Fresh blend improvements over sparse: SNLI +49 gains/-37 losses (McNemar exact two-sided p=.2354); BoolQ +33/-31 (p=.9007). Exploratory unadjusted tests, no robust superiority. Context encoder alone worse on SNLI; BoolQ overfits, transfer not a robust improvement.

| Selective gate | Correct / accepted | Precision | Refused |
|---|---:|---:|---:|
| SNLI sparse |673/829|81.18%|371|
| SNLI blend |718/906|79.25%|294|
| BoolQ sparse |229/300|76.33%|300|
| BoolQ blend |211/271|77.86%|329|

Both blends meet the pilot 75% precision threshold on fresh samples; sparse also meets it. SNLI blend accepts more at lower precision, BoolQ blend yields fewer correct admitted answers; not equal coverage. Gate thresholds selected on reused cal independently. No default promotion. Rotated passage sensitivity (original gold retained, not correct labels for swapped contexts): blend SNLI857->631, changed463/1200; BoolQ397->366, changed147/600. Not proof of faithful evidence selection. No gold supporting spans, no logical verifier or new cognitive-cycle integration.

## Reproduction and resources
CPU VPS two visible cores, Python3.14.4 NumPy2.5.5 OPENBLAS_NUM_THREADS=1, DuckDB1.5.0 for data preparation only. Initial training wall NLI22.85s (62404 KiB peak single-process RSS), direct8.98s (59352 KiB), transfer8.97s (59432 KiB). Full original final weights and epoch histories repeated byte-identical; fresh evaluation rerun identical original scores/logit digests, added sparse gate diagnostic; seven gradient checks and one padding control PASS, frozen #88 manifest PASS. No native sanitizer claim; Python research implementation. Final evaluation wall2.36s/RSS61976 KiB including all five checkpoints, dataset, scoring and timing; not total deployed memory. Parameter payload NLI803340 B, BoolQ803144 B (about .766 MiB each), model files slightly larger. Active blend additionally requires sparse head393216/262144 B respectively; sum both active blends 2267844 B excluding runtime/libs/other II. First100 BoolQ resident requests include sentence selection/tokenization and logits, no model load or complete response: p50 sparse/early-neural/blend from results.json (roughly .24/.34/.56ms initial run); no quality-matched speed claim. See results.json, history.json, resources.txt.

Reproduce with pinned #95 data/artifacts and new test file:
```sh
curl -fL -o WORK/snli-test.parquet https://huggingface.co/datasets/stanfordnlp/snli/resolve/main/plain_text/test-00000-of-00001.parquet
# use DuckDB data environment for prepare
python prototype/v2/token-encoder/prepare.py PRIOR WORK
# use pinned NumPy runtime for train/evaluate; each command separately.
mkdir -p WORK/repro
for stage in nli direct transfer; do
 OPENBLAS_NUM_THREADS=1 python prototype/v2/token-encoder/encoder.py PRIOR WORK "$stage"
done
for stage in nli direct transfer; do
 OPENBLAS_NUM_THREADS=1 python prototype/v2/token-encoder/encoder.py PRIOR WORK/repro "$stage"
done
OPENBLAS_NUM_THREADS=1 python prototype/v2/token-encoder/evaluate.py PRIOR WORK
```
PRIOR = ii-v2-entailment-20261216; WORK = ii-v2-token-encoder-20261216. For original sequence first-epoch files only saved in repeat; current code saves both. Original and repeated final checkpoints equal. Private raw records and weights retained on VPS. Manifest deterministic from pinned data.

## Decision
GO for isolated context encoder and controlled transfer experiment; NO-GO for default promotion, broad understanding or external-model comparison. Weak lexical baseline still competitive at lower cost; avoid increasing architecture complexity blindly. Next explicitly supervised predicate/argument/event relation alignment using existing #80 models, compare against this frozen sparse/context baseline with separate evidence and answer metrics. Then evaluate in shared cycle with a typed task router, no hidden oracle. V2-04 open, V2-07 NOT RUN, mass education/public access NO-GO.
