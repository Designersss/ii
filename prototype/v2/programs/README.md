# V2-04 — executable semantic programs, first real supervision

Parent #72, base 79b242113cc245e72b8e9201798a07e3a7123cae. Standalone bounded C++20 program decoder and retrieval, then integrated research mode in existing native II. No external pretrained model or runtime Python. This experiment extends the preceding raw 0/2319 result; it does not pass the semantic quality gate.

## Data and method
GSM8K MIT, openai/grade-school-math commit 3101c7d5072418e28b9008a6636bde82a006892c, official train SHA256 17f347dc51477c50d4efb83959dbb7c56297aba886e5544ee2aaed3024813465. Stable normalized-question hash split: 6031 fit, 1442 dev (all rows evaluated). Extract arithmetic annotations as restricted RPN, replay rational arithmetic and check final answer; reject ambiguous quantities, unmatched constants, bounds, syntax or nonmatching gold. 2961 fit/692 dev extracted, 2956 fit actually supported by native tokenizer/grammar. MathQA train only, archive https://math-qa.github.io/math-QA/data/MathQA.zip SHA256 7344f30456a7aef3176d4866cc953b35b41bec44eda6b00cdbcfde2876b2f07a, 29837 train rows, 6653 exact validated arithmetic programs; joint 9614 rows/9574 native examples. No MathQA options supplied at runtime. Corpus remains private lab input; no raw data/model weights committed. Exact normalized question overlap joint fit vs dev, official GSM8K-test and SVAMP zero; near duplicates not assessed.
Decoder: hashed lexical/slot features and autoregressive restricted stack grammar, AdaGrad, seed 2026121508, 8 epochs, width 10 beam, exact bounded rationals, independently replay stack/tree evaluation. Retrieval: hashed TF-IDF nearest examples with matching quantity count, top 8, weighted agreement on computed value. Correct arithmetic execution is not semantic correctness. Both trained from scratch, bounded and not general semantic models.

## Evaluation
Development all 1442 rows, not just extractable subset:
| configuration | candidates | exact |
|---|---:|---:|
| GSM decoder |1262|52|
| GSM retrieval |1262|67|
| Mixed decoder |1262|36|
| Mixed retrieval |1262|73|
Development selection gate: >=75% precision and >=30 accepted on finite score/margin grid. All fail; decoder/retrieval agreement also low (16/64 GSM, 12/47 mixed). Best unfiltered candidate by dev exact count: mixed retrieval. No promoted model. Official raw GSM8K test 48/1319 exact,1121 wrong,150 refused; SVAMP 31/1000 exact,969 wrong,0 refused. All normal word-problem results gated to unsupported; research-word-problem returns explicitly marked candidate. No other model evaluation. Public raw test now observed, do not tune on its scores.
Official test digests and sources in portfolio.py and prior integrated README. Raw-index.json includes row-order correctness codes and exact candidates for correct rows, full raw JSONL digests; full raw predictions retained on VPS. No user or global writes. Integrated runtime shares old modes and exposes independent word-problem modes, not automatic natural-language fallback. Old source unchanged.

## Reproduce
GCC 15.2, Python 3.14.4, CPU VPS. Download the pinned datasets as in prior README, MathQA archive from URL above; run `bash prototype/v2/programs/run.sh /absolute/path/to/datasets /absolute/path/to/MathQA.zip /absolute/path/to/output`. Training, frozen model digests and dev selection reproduced exactly. One VPS executor invocation timed out after all model checks, remaining steps completed separately on same artifacts. Native raw parity standalone/integrated 2319/2319, fail-closed gate, 18 prior core +5 program controls, integrated UBSan smoke PASS (full sanitized external suite not run). Results.txt captures actual run. Binary 503936 B, mixed index 1929742 B, smoke RSS 10932 KiB including loaded index, not peak full workload. Candidate latency includes incorrect predictions; not proof of speed at equal quality. Model weights reproducible from scripts and pinned data, intentionally not in Git.
Previous transfer failed due to VPS connection timeout after first source checkpoint 57a6c1a. Remaining artifacts now uploaded from VPS. No automatic promotion.

## Decision
V2-04 quality gate FAIL. Prioritize contextual learned grounding and program selection, not more superficial lexical features. V2-07 external-model comparison NOT RUN; mass education/public release NO-GO.
