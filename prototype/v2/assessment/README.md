# V2-04–06 — independent new-family capability diagnostic (#72)

Frozen II cycle #93, parent 2f453b2001004f6ad4f8218bf6d4fdd72a38f25b. Hypothesis: the unified research cycle may generalize to previously unevaluated task families without retraining. This is a new-family public benchmark subset diagnostic, not hidden testing, official complete benchmark scores or V2-07 external-model comparison. No changes to the controller, weights, task admission or ranking. Existing failed semantic gates stay closed.

## Sources and sampling
- [ASDiv](https://github.com/chaochun/nlu-asdiv-dataset), Miao et al. ACL 2020, revision 883f90a9a65bf00304ba8f37423910fe743abc47, CC BY-NC 4.0, research only. 2305 English math word problems. Sample 200 by seeded hash of original ID. Exact normalized question overlap exclusion against combined supervised program fit, GSM8K train and FinQA train/dev/test: zero ASDiv rows excluded. Not a complete audit against all prior training data or semantic near-duplicates.
- [BoolQ](https://huggingface.co/datasets/google/boolq), Clark et al. NAACL 2019, CC BY-SA 3.0. Validation rows 0:100, pinned Hugging Face rows API JSON (original storage endpoint returned HTTP 403). Not a random sample of full validation. Question and passage supplied, no gold, answer expected yes/no.
- [DROP](https://registry.opendata.aws/allenai-drop/), Dua et al. NAACL 2019, CC BY-SA 4.0. Original archive SHA256 39d2278a29fd729de301b111a45f434c24834f40df8f4ff116d864589e3249d6 matches published dataset metadata; 9536 dev questions. Select 200 by seeded hash of passage ID + within-passage position + query ID (original IDs not globally unique). Include all answer types. No answer-type hint or gold at inference.
Seed II-independent-20261216-v1; manifest.json records selected IDs and all source digests, frozen before inference/scoring. Manifest SHA256 2619685a1afd109c5531efe521ad56c0ab707d594bbb4feb4ada596a1155a926. Separate input-only and gold files; no training on these samples, no post-score selection. New benchmark families for integrated cycle; underlying public texts may overlap earlier corpora, not fully audited. No raw text redistributed.

## Method and metrics
Exactly #93 controller and private pinned artifacts. Three modes: normal (all research gates closed), research (frozen candidate generator), explore (additional dynamic/composition candidates, frozen top selection unchanged). Plain math as flattened Body + Question. Passage supplied as one pre_text field in existing document request for both reading tasks, no table; no adaptation or new reader. No numeric extraction from gold at runtime. Baseline fixed first visible numeric token (math/passage) or always true (BoolQ), deliberately weak sanity checks, not strong systems. ASDiv numeric exact via Fraction after removing one trailing parenthesized unit; 185/200 parseable, 15 unscored, still in full denominator. BoolQ case-insensitive yes/no/true/false; other candidate types wrong. DROP custom single-answer exact with rational equivalence or lowercase whitespace normalization, any annotated reference, no official punctuation/token F1 or multiple-span evaluator; multiple-span answers not supported by this scalar system. 133/200 have at least one numeric singleton reference. Full denominator remains 200. No cross-category aggregate superiority metric.

| Category | Normal correct/refused | Research and explore correct/accepted | Wrong / unscored accepted / refused | Simple baseline correct |
|---|---:|---:|---:|---:|
| ASDiv (200) |0/200|7/158|138 / 13 / 42|1|
| BoolQ (100) |0/100|6/32|26 / 0 / 68|70|
| DROP (200) |0/200|5/163|158 / 0 / 37|4|

All 500 normal requests refused. No invalid inputs or execution failures in completed evaluations. ASDiv 7/185 scoreable, 7/200 full denominator; precision on scoreable accepted 7/145. BoolQ only 9 valid boolean answers, 6 correct, 23 wrong-type numeric outputs; coverage of valid output type 9%. DROP 5/133 numeric-reference rows, 5/200 all; no other types correct. Research and explore selected status/value identical 500/500. Oracle (gold-assisted correct candidate anywhere, not achieved accuracy): BoolQ frozen20, dynamic20, composed21, union29/100; DROP frozen27, dynamic28, composed17, union31/200. More search alone does not solve semantic interpretation or ranking. The current reader is fundamentally numeric, not a general passage QA engine. Do not compare against LLM scores from unrelated splits or prompts.

## Resources and reproducibility
CPU VPS AMD EPYC-Rome x86_64, 2 visible cores, 7934 MiB RAM, Python3.14.4, NumPy2.5.5, OPENBLAS_NUM_THREADS=1. Each mode launched in separate worker process, OS cache not cleared; controller reused across batches of32, native subprocesses launched per batch. Linux /proc child tree sampled approximately every25ms plus collection overhead, sums RSS (double-counts shared pages) and PSS (proportional sharing). Sampling may miss short-lived peaks; incomplete samples excluded and counted, not a hard memory cap test. Monitor itself excluded. Per-request measurements first10 per category with resident controller, include subprocess startup/verification but not initial controller load; p95 is maximum at n10, not a stable latency percentile. No provider resource or energy inference. Full raw timing/quality counters in results.json.

| Mode | Sampled peak tree RSS KiB | PSS KiB | Full worker launch+evaluation wall s |
|---|---:|---:|---:|
| Normal |48540|31003|0.239|
| Research |133696|56400|4.649|
| Explore |167900|77181|26.712|
| Explore repeat |167012|77132|27.345|

Full worker wall includes import/load, 500 batch tasks and 30 extra single-request timings, record serialization and exit. First500 exploration: 4857 native candidate commands, 9725 source checks, 5102 register comparisons, 6385 retrieval requests (48 register-conditioned), 42408 composition expansions, 7 delegated/204 inline nonempty report requests. Complete exploration replay 500/500 exact output/evidence/alternatives, same digest c8a5e191a39e2977a93ac470bef4053505a097fcd9a95efa99485c00dc9c5a31. Initial multi-command tool invocation exceeded 45s after first exploration completed; repeat executed separately and passed. Frozen multistep checksums PASS, cycle.py SHA256 3a8e163a87a816e34cfab19293436b4319e851a583ee51a34768fe011c514487. No new native code or sanitizer run. No speed claim from rapid refusals. Whole-system deployed size, reliable peak resource cap and matched-quality performance remain unverified.

Reproduction (prior private #93 artifacts and exact source files):
```sh
mkdir -p OUTPUT
curl -fL -o OUTPUT/asdiv.xml https://raw.githubusercontent.com/chaochun/nlu-asdiv-dataset/883f90a9a65bf00304ba8f37423910fe743abc47/dataset/ASDiv.xml
curl -fL -o OUTPUT/boolq.json 'https://datasets-server.huggingface.co/rows?dataset=google%2Fboolq&config=default&split=validation&offset=0&length=100'
curl -fL -o OUTPUT/drop.zip https://s3-us-west-2.amazonaws.com/allennlp/datasets/drop/drop_dataset.zip
python prototype/v2/assessment/prepare.py /srv/devtools/workspace OUTPUT
# Run these individually to respect executor timeout; use the pinned Python environment.
OPENBLAS_NUM_THREADS=1 python prototype/v2/assessment/assess.py launch /srv/devtools/workspace OUTPUT normal 1
OPENBLAS_NUM_THREADS=1 python prototype/v2/assessment/assess.py launch /srv/devtools/workspace OUTPUT research 1
OPENBLAS_NUM_THREADS=1 python prototype/v2/assessment/assess.py launch /srv/devtools/workspace OUTPUT explore 1
OPENBLAS_NUM_THREADS=1 python prototype/v2/assessment/assess.py launch /srv/devtools/workspace OUTPUT explore 2
python prototype/v2/assessment/assess.py score OUTPUT
```
Original downloaded bytes and full per-request records retained privately at ii-v2-independent-20261216. If source API changes, pinned digest check fails. No model or dataset bytes in Git.

## Decision and next gate
NO-GO general semantic quality, V2-07 full comparison NOT RUN. Do not spend further effort on more beam width, subagents or arithmetic rules before fixing grounding. Next use existing #80 predicate/argument model as a replaceable evidence encoder and test a learned passage entailment / typed answer router with separated training and calibration, including nonnumeric queries; compare against majority and a strong simple textual classifier. Explicitly measure evidence/answer-type grounding, answer accuracy, wrong/refused and total resources on untouched samples (do not optimize on this manifest). Proposed research admission criterion on separate calibration: >=75% precision and >=30 accepted for each supported route, independent holdout reporting; not a user-approved final noninferiority threshold or broad release gate. Only promote if robust end-to-end benefit over frozen cycle. Future comparison should include strong compact local baseline and earlier C under equal evidence/budgets, report cloud quality/latency separately. Mass education/public release NO-GO.
