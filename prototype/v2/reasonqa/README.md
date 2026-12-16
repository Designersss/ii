# V2-04 — question-conditioned candidate ranking and bounded comparison

Refs #72; parent 18e2692b9f471058b51534832a5e822270520f9b. Research-only; no default runtime or global knowledge changes. Hypothesis: question-conditioned local candidate features and explicit binding of compared document titles improve retrieval and answer quality. HotpotQA includes bridge and comparison questions requiring supporting facts ([paper](https://aclanthology.org/D18-1259/), [benchmark](https://hotpotqa.github.io/)). This is a bounded feature-based experiment, not a reproduction of a neural multi-hop system or a complete question decomposition model.

## Data and method
Reuse frozen #82 training rows 1000–1199 and weights (same hashes in #82). Previously observed validation 1000–1099 now development only; fresh validation 1200–1299, fixed before scoring, API response SHA256 2873db7f403246c41f45e5a9ca82dfb0e1a69927bf7513411943f855da9bdfc6. Exact ID/normalized-question overlap zero across all three partitions, near-duplicate/shared Wikipedia facts not assessed. 200 train, 100 dev, 100 fresh validation. No external model weights other than existing replaceable spaCy parser/NER, no LLM inference. No test type, labels or supporting facts used for inference or selection.

Learn a 1024-float additive answer head from gold candidate spans in training only: question/relation token overlap with candidate neighborhood, relative position, lexical cues, named document overlap and hashed local features. Reuse #82 rank class, pairwise logistic loss, eight epochs, seed 2026121604. Blend with frozen answer ranker. Route when exactly two distinct document titles (terminal parentheticals stripped) match question surface and comparison-like cue exists, reject nested/ambiguous aliases; override document pair, retain sentence ranker. Bounded date hypothesis for older/younger/born-first choice questions: read first sentences, infer birth year from explicit 'born' or early parenthetical year, compare two distinct years; ties/missing dates abstain from this path. This parenthetical heuristic can confuse another date with birth and is NOT semantic verification. Computed answer/source sentences replace extraction only when eligible; otherwise fallback produces an unverified extractive candidate. No actual general comparison reasoning, no proof or global promotion.

Development grid: modes answer-only, route, comparison; weights 0,.25,.5,1,2 plus unchanged #82 baseline. Select joint EM then answer EM then simpler/lower-weight order. Frozen selection comparison + .5. Development unchanged baseline 52/100 both docs, 13 EM, 2 joint EM; selected 70,16,3 respectively. Date path applied twice, one correct with exact supports, one wrong. All development variants in results.txt. No changes after fresh validation scores. 

## Fresh held-out evaluation
100 questions (77 bridge,23 comparison), same official-style #82 normalized scores (not full official scorer, small contiguous diagnostic block, not representative full benchmark). Both modes always produce candidates, not reliable answers.
| Metric | Frozen #82 | Selected |
|---|---:|---:|
| Both supporting documents |55|65|
| Both docs, comparison only |10/23|21/23|
| Both docs, bridge only |45/77|44/77|
| Supporting macro F1 |52.0381%|55.5714%|
| Supporting micro F1 |52.9851%|56.3433%|
| Exact supporting sets |7|8|
| Answer EM |10|10|
| Answer F1 |12.3714%|12.1%|
| Joint EM |1|2|
| Wrong candidates |90|90|

19 title routes (16 annotated comparison,3 bridge); date comparison path never applied on fresh block. Correct answer candidate in selected evidence 41/100 for both methods; exact candidate available anywhere 71/100. Extracted source provenance is not proof of answer. The retrieval improvement is useful but no answer accuracy gain; paired uncertainty not estimated. Joint gain one case is not evidence of robust advantage. No production promotion. 

## Reproduction and tests
CPU VPS Python 3.14.4, spaCy 3.8.21, NumPy 2.5.5, en_core_web_sm 3.8.0, same #82 environment. New artifact answer.npy 4224 B, plus 13012 B frozen weights (excludes parser, corpus, features). Refit peak RSS 376224 KiB/1.36s; heldout evaluation two methods, process peak RSS 181240 KiB/16.26s including load, batch15.051s; not a full native system speed measurement. 12 bounded unit controls, 1800 repeated-config metric accounting rows; computed years checked against source text and winner arithmetic (not validation of birth semantics). Refit byte-identical; repeated dev/heldout predictions' metric and operation records and selection byte-identical. Full feature preparation not repeated. VPS timed out before second feature block; connection recovered, both completed. No native port or sanitizer claim.

Use #82 frozen workspace with extra pinned validation response:
```sh
curl -fL -o validation-1200.json 'https://datasets-server.huggingface.co/rows?dataset=hotpotqa%2Fhotpot_qa&config=distractor&split=validation&offset=1200&length=100'
bash prototype/v2/reasonqa/run.sh PYTHON DOCQA_WORK OUTPUT STAGE [OFFSET]
```
Stages prepare 1000, prepare 1100, train, dev, heldout, verify. Original commands run individually; consolidated script not fully replayed. Raw metric/operation files and weights in private VPS ii-v2-reasonqa-20261216. Repo stores compact per-row score/index and hashes, no raw corpus.

## Decision
V2-04 remains open. Stop adding ad hoc arithmetic/date or retrieval features to the same HotpotQA family: answer grounding is still the fundamental bottleneck. Next use explicit question decomposition and intermediate relation supervision (for example 2WikiMultiHopQA or Break after license/data verification), measure subquestion grounding and answer composition separately. Preserve current native memory and verified skills, keep language hypotheses separate. Full V2-07 external comparison NOT RUN; mass education/public release NO-GO.
