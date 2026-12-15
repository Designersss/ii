# V2-04 — real document QA: retrieval and extractive grounding pilot

Refs #72; parent fff05a185a45f8646ab1a2d83028c8c4b7e00813. Research-only, no change to default runtime or global knowledge, no other-model comparison. Hypothesis: learned document pair and supporting sentence selection using lightweight lexical and document links improves candidate coverage versus a simple lexical method. Research precedents: [HotpotQA](https://aclanthology.org/D18-1259/), [Document Graph Networks](https://aclanthology.org/D19-5306/), [DFGN](https://aclanthology.org/P19-1617/). This experiment is not a reproduction of those neural systems, and the graph is only a lexical title-link feature, not a learned general entity representation.

## Data and method
HotpotQA distractor, [hotpotqa/hotpot_qa](https://huggingface.co/datasets/hotpotqa/hotpot_qa), CC BY-SA 4.0. Fixed contiguous train rows 1000–1199 and validation rows 1000–1099, chosen before scoring and distinct from prior 8-row V2-02 pilot. API response SHA256 checked by docqa.py: train-1000 7f77f2192d211fe21ae2b282bd83de663f6278c37b550d1d2c69180f2212f37e, train-1100 b621f6853676e67209958875b412a2854c5e6ae68960ef9c74548526040c8913, validation-1000 422efb78ed3f8c205fae0223b2a94b71d85045a5f7fad4792914f109efec009d. Exact train/validation ID and normalized question overlap zero; near-duplicates and shared Wikipedia facts not assessed. Small sample, not official full split, not independent generalization evidence for the entire corpus. Raw files retained on VPS only.

Three independent sparse additive ranking models (1024 float32 weights each, 3072 trained scalars, hashed categorical and numerical features), pairwise logistic loss, AdaGrad, fixed seeds 2026121601/2/3, eight epochs, up to 12 negative samples per positive. Document pair uses question/title/content overlap, union coverage, exact title mention links and common tokens. Sentence rank uses lexical overlap, title overlap, position and document score. Candidate generation uses pretrained replaceable spaCy en_core_web_sm 3.8.0 syntax/NER (no LLM), named entities, noun chunks up to 8 tokens and numeric spans; no gold at inference. Answer rank trained on normalized exact answer spans within gold supporting sentences. No yes/no inference, comparison execution, compositional proof or #80 semantic classifier integration. Both modes select two documents and three sentences (one per document and next ranked sentence), use identical trained answer ranker and reject candidate literal already in question. Lexical mode ranks documents/sentences by simple weighted overlaps; learned mode ranks by learned pair and sentence weights. No separate untrained answer baseline, so differences cannot isolate graph feature contribution. All selected text spans verified against source substring; this is extraction provenance, not semantic entailment or truth. Validation labels used only for scoring and a post-hoc gold-support oracle; no tuning on validation.

## Results
100 validation questions: 78 bridge, 22 comparison. All returned candidates, no abstention policy deployed. Exact match and token F1 use official-style normalization (not official scorer execution); supporting facts exact set, micro and macro F1 reported; joint EM requires answer and all supports exact.

| Metric | Lexical retrieval + trained answer head | Learned retrieval + trained answer head |
|---|---:|---:|
| Both gold docs |36/100|52/100|
| Gold document occurrences retrieved |135/200|148/200|
| Supporting sentence TP |133/300 predicted, 245 gold|152/300 predicted, 245 gold|
| Supporting facts macro F1 |48.49%|54.85%|
| Supporting facts micro F1 |48.81%|55.78%|
| Exact supporting sets |2|5|
| Exact answer |9|13|
| Answer F1 |11.3%|17.9%|
| Joint EM |1|2|
| Wrong candidates |91|87|

Bridge exact 8/78→12/78, both documents 22→50. Comparison exact unchanged 1/22, both documents deteriorate 14→2; do not make learned pair selector unconditional. Exact gold answer candidate exists anywhere in 76/100, among selected sentences 33/100 lexical and 49/100 learned. Gold-support oracle (supplies correct supporting sentences, NOT deployable) with same answer ranker yields 18/100 EM, 23.55% answer F1; 76/100 exact candidate available. This diagnoses both candidate ranking and non-extractive/semantic limitations, not a real result or upper bound on all possible algorithms. No general multi-hop reasoning demonstrated. 200 independent prediction/source offset and support-count checks PASS, no truth proof. All results are explicitly candidates, no automatic promotion.

## Reproduction and resources
CPU VPS Python 3.14.4, spaCy 3.8.21, NumPy 2.5.5, en_core_web_sm 3.8.0. From private workspace download pinned API responses:
```sh
curl -fL -o train-1000.json 'https://datasets-server.huggingface.co/rows?dataset=hotpotqa%2Fhotpot_qa&config=distractor&split=train&offset=1000&length=100'
curl -fL -o train-1100.json 'https://datasets-server.huggingface.co/rows?dataset=hotpotqa%2Fhotpot_qa&config=distractor&split=train&offset=1100&length=100'
curl -fL -o validation-1000.json 'https://datasets-server.huggingface.co/rows?dataset=hotpotqa%2Fhotpot_qa&config=distractor&split=validation&offset=1000&length=100'
```
From root use `bash prototype/v2/docqa/run.sh PYTHON WORK STAGE [OFFSET]`, stages prepare 1000, prepare 1100, fit, evaluate, verify. Absolute Python/work paths. Initial one-call preparation timed out after 150/200 (executor limit), resolved by splitting and saving numeric feature blocks. Both blocks prepared successfully. Fit rerun from same feature blocks and evaluation repeated byte-identical weights, full prediction/source records and metrics. Full feature regeneration not repeated and consolidated script not run end-to-end. Frozen digests and raw per-row metrics index in repo; complete raw predictions and data remain on VPS ii-v2-docqa-20261216. No raw corpus redistributed.
Rank artifact 13012 B (excludes parser, documents, feature arrays and code); refit process RSS 444448 KiB/2.29 s; evaluation process peak 181324 KiB/13.25 s, includes model/parser loading and two modes plus oracle, batch 12.159s. No native port, no comparable end-to-end per-request latency, no speed claim. This is a new bounded laboratory pipeline; #80/#81 native memory and default runtime unchanged.

## Decision
V2-04 remains open; 13% exact and 2% joint insufficient for production. Learned retrieval improves bridge subset but fails comparison subset; need question-conditioned relation/answer grounding and explicit comparison reasoning, with training on appropriate annotated sources and fresh independent validation. Existing lexical/graph retrieval may be useful as replaceable tool, not proof engine. Keep candidate provenance separate from correctness. V2-07 full comparison NOT RUN; mass education/public release NO-GO.
