# V2-04 — learned textual entailment and typed boolean candidate reader (#72)

Parent 28e974d5031b2d26cf31da60c26ebd5de972b598. Hypothesis: a small learned relation head can improve grounding over question-only statistics, and NLI supervision can transfer to yes/no QA. Motivated by [SNLI](https://nlp.stanford.edu/projects/snli/) and [BoolQ: Exploring the Surprising Difficulty of Natural Yes/No Questions](https://aclanthology.org/N19-1300/), which reports transfer from entailment corpora. This is not a reproduction of their neural architectures; no pretrained LLM or imported model weights. Prior #80 predicate/role model not yet integrated: this is a lexical relation baseline to establish whether more expensive grounding is justified. No changes to #93 default cycle.

## Inputs and split
Pinned HF parquet SHA256 in prepare.py. SNLI CC BY-SA 4.0, labels 0 entailment,1 neutral,2 contradiction per dataset card. Original Stanford download unavailable (connection error); use verified HF LFS bytes. BoolQ CC BY-SA 3.0. DuckDB 1.5.0 isolated data preparation environment, not inference dependency. English only. SNLI train 550152 rows, dev10000; remove invalid labels and exact normalized premise overlap with dev, sample 30000 fit,1200 valid dev by hash of fixed seed and file row number. BoolQ train9427: partition by normalized passage hash into fit8234/cal1193, exclude exact shared questions/passages (0 additional exclusions). Fresh BoolQ validation subset600 from2248 eligible rows; exclude prior #94 rows0:100 and any exact normalized question/passage appearing in train or exposed subset. Sample by seeded hash of original row index. Source family was seen in #94 diagnostic; new rows used only for evaluation. Near-duplicate, cross-corpus and pretrained-corpus contamination not audited. Official test not used. Manifest SHA256 3cee5e96a1c1f3ead778abc36cb6872942898aebec3bbc704a655b34f2eac5b8, seed II-entailment-20261216-v1; deterministic prepare.py recreates private manifest and rows. No raw text or weights committed.

## Method
Reuse #80 native C++20 AdaGrad trainer, 32768 hashed slots, 6 epochs, seed2026121521. Hypothesis-only lexical head vs paired text relation head (word and bigram overlap, simple suffix stripping, negation, numbers, local adjacent-token alignment and lexical features), capped128 features. These are learned statistical associations, not formal entailment or explicit predicate/argument representations. SNLI outputs three categories; no claim that neutral means contradiction. BoolQ: use same question-only baseline or lexical best-sentence pairing, select up to two source spans by fixed overlap score. Pair mode uses first span only; transfer adds discretized frozen NLI logits on top two spans (raw question, not declarative conversion). Train separate binary heads with identical fit rows. Gate by largest calibration coverage with >=75% precision and >=30 accepted on fixed margin grid. Margins not calibrated probabilities. All modes reported on fresh holdout, no post-holdout tuning/selection.

## Results
SNLI valid dev subset (ordinary classification accuracy, not full official test):
| Method | Exact /1200 |
|---|---:|
| Hypothesis only |688 (57.33%)|
| Paired premise/hypothesis |811 (67.58%)|

Paired confusion matrix (rows actual, cols predicted; entailment/neutral/contradiction): [[278,72,54],[51,249,79],[49,84,284]]. No claim robust formal reasoning. BoolQ held-out subset:
| Method | Correct /600 | Wrong | Gated correct/accepted | Gated refused |
|---|---:|---:|---:|---:|
| Always yes |369|231|not gated|0|
| Question only |364|236|39/54|546|
| Paired text |381|219|209/279|321|
| NLI transfer |378|222|202/272|328|

All unfiltered methods return a boolean for every row. On calibration pair444/589, transfer446/586 pass precision threshold; frozen holdout gates 74.91% and74.26% respectively, both below75%; question-only72.22%. NO-GO automatic promotion. Paired text vs majority +88 gains/-76 losses (exact paired McNemar p=.3904); vs question-only +72/-55 (p=.1554); transfer vs pair +8/-11 (p=.6476). Exploratory unadjusted p-values, no robust superiority. NLI transfer failed to improve this design. Rotate passages by one row as sensitivity diagnostic, keeping original gold (not true labels for swapped contexts): pair381->328 exact, transfer378->337, both change215/600 predictions; question-only invariant364. Indicates dependence on passage, not proof of correct evidence use. No gold supporting spans in BoolQ, so selected spans only provenance, not verified support.

## Typed reader and verification
reader.py exposes explicit task enum entailment/boolean, bounded premise/query and checked model digests, returns candidate with exact source span/digest, semantic_verified=false; normal mode returns unsupported before scoring. Task kind provided by caller; no automatic semantic router, no writes, no external inference. Not connected to default #93 cycle, no quality admission. BoolQ pair provenance first retrieved sentence; SNLI full premise. No cross-request state. 1800 adapter parity checks (600 BoolQ,1200 SNLI), gate verified on all600, four feature controls and four input controls. Rebuilt native trainer and repeated complete feature generation/training/evaluation with identical weight and record digests and metrics (except wall time); no native sanitizer claim. Frozen historical sources unchanged. Python/NumPy2.5.5 runtime, GCC15.2, CPU VPS2 visible cores. Training+evaluation replay13.16s, max single process RSS66004 KiB (includes training/data/scoring, not tree memory). NLI pair393216 B, direct BoolQ pair262144 B; two heads655360 B, reader also loads transfer head262144 B (917504 B loaded weight payload). All five experimental heads1572864 B. Excludes runtime, source, OS and other II components. Resident direct BoolQ adapter first100 holdout requests p50 .224ms, p95 .297ms, max .338ms (includes source span and digest, not initial model load, no whole-II comparison). No quality-matched speed claim.

Reproduce with pinned parquet:
```sh
# Download from the exact HF paths below and verify prepare.py PINS.
# google/boolq/resolve/main/data/{train,validation}-00000-of-00001.parquet -> bool-{train,dev}.parquet
# stanfordnlp/snli/resolve/main/plain_text/{train,validation}-00000-of-00001.parquet -> snli-{train,dev}.parquet
# Use https://huggingface.co/datasets/ prefix.
python -m pip install duckdb==1.5.0  # isolated data preparation env
python prototype/v2/entailment/prepare.py WORK
g++ -std=c++20 -O3 -Wall -Wextra -Werror prototype/v2/semantics/fit.cpp -o WORK/fit
OPENBLAS_NUM_THREADS=1 python prototype/v2/entailment/train.py WORK WORK/run
OPENBLAS_NUM_THREADS=1 python prototype/v2/entailment/train.py WORK WORK/repro
OPENBLAS_NUM_THREADS=1 python prototype/v2/entailment/verify.py WORK WORK/run WORK/repro
printf '%s\n' '{"task":"boolean","premise":"A cat is asleep.","query":"Is the cat asleep?"}' | python prototype/v2/entailment/reader.py WORK/run WORK/run/results.json --research
```
Private raw data and artifacts retained at ii-v2-entailment-20261216. See results.json, verification.json, resources.txt.

## Decision
GO for isolated typed reader and relation-supervision baseline, NO-GO for reliable semantic understanding or default promotion. Need stronger context-dependent representations beyond sparse lexical overlap; next compare a compact train-from-scratch learned token interaction encoder and actual predicate/argument alignment against this baseline using separated data, not reuse fresh holdout for tuning. Do not equate 63.5% binary accuracy with general understanding. V2-04 open, V2-07 NOT RUN, mass education/public access NO-GO.
