# V2-04 — cross-sentence binding and local movement-state memory

Refs #72; parent 72971fc08f2a5769af020996ca6e63ea03bb81c7. Research-only, no change to default runtime or global knowledge. Hypothesis: the learned predicate/role component from #80 can help bind participants across sentences and support multi-event question answering. Compare with a simpler syntax-only adapter and a no-link ablation. This experiment evaluates a bounded discourse operation, not general coreference.

## Data and method
Use pinned bAbI v1.2 English QA11 basic-coreference and QA13 compound-coreference, official train/test splits, archive https://s3.amazonaws.com/text-datasets/babi_tasks_1-20_v1-2.tar.gz SHA256 84f5296ab9a1ad0dc9464e08c491d65cd08830fca3acae9ab86f75e0fb81573c (CC BY 3.0; see earlier BABI-multifact). 1000 official test questions and 2000 statements per task. New tasks for this project; synthetic templated stories, not real free-form language. No corpus redistributed. Freeze #80 learned predicate/role weights and same spaCy syntax dependency. Derive person/place/verb vocabulary from train only, and role compatibility sets from learned predictions on syntactically recognized train statements. Four people, six locations, four movement lemmas. Train-only role map has no destination label for travel. The mapping is a domain adapter, not general event semantics.

Parse raw sentences using spaCy; bounded movement event candidate requires one verb root, subject, coordinated subject group if present, destination with 'to' attachment, train vocabulary. The learned mode additionally requires predicted predicate and compatible head roles at frozen .5 margin. No-link mode does not resolve pronouns. Syntax and learned modes resolve he/she to the most recent explicit singleton group, they to the most recent explicit plural group, with no gender model. Query form restricted to 'Where is NAME?' and supplied story boundaries. Unresolved event conservatively clears state and antecedent, preventing stale answers but reducing coverage. No test answer or supporting ID used to derive events or resolve references. No new classifier weights trained. All train and test syntax analysis cached by exact sentence (840 unique strings across both splits); not a zero-shot or unseen-language experiment.

Native C++20 memory.cpp uses unchanged R07.1 Memory for sentence-local evidence. The process receives grounded statements and participant groups, not text or gold answers. Explicit group stores anchor record IDs; a pronoun-resolved update must use the current explicit group with exact member set, active antecedent evidence and matching scope. A location query verifies latest state record and, for linked events, its preserved antecedent record and source locators. Unknown input invalidates all live locations. Reset discards prior context. Output 'hypothesis', not global fact. Evidence supports the supplied grounded hypothesis and reference; it does not prove correct parsing, real-world truth or arbitrary inference. No persistent context, unrestricted pronoun resolution, cross-document linking, causal reasoning, or default chat integration. Independent Python dictionary replay receives the same grounded events and checks values and support IDs for every result.

## Results
Frozen official test: all rows, answer exact match and exact support-ID set. Each task has 1000 questions; there are no wrong answers in these configurations, but substantial refusals.

| Task / method | Correct with exact support | Wrong | Refused |
|---|---:|---:|---:|
| QA11 no link | 0 | 0 | 1000 |
| QA11 syntax | 670 | 0 | 330 |
| QA11 learned-gated | 203 | 0 | 797 |
| QA13 no link | 0 | 0 | 1000 |
| QA13 syntax | 722 | 0 | 278 |
| QA13 learned-gated | 243 | 0 | 757 |

Syntax extraction accepts 1741/2000 and 1735/2000 statements; linked replay accepts all those and resolves 741/735 pronoun events. Learned-role gate initially accepts 1021/2000 and 1028/2000 statements, after context invalidation replay accepts 838/831 events with 260/255 linked. Thus learned gate reduces coverage rather than improving correctness; syntax+memory exact 1392/2000, learned-gated 446/2000. All correct answers have correct support sets. No-link zero is a deliberately conservative invalidation ablation, not a strong external baseline. 6000 paired native/Python query results incl refusals, 9 native controls (including wrong/stale group, history, missing anchor, isolation, unknown), UBSan all configurations parity PASS. Native group/evidence verification strengthened after first run; answer results unchanged. Full reproduction run.sh repeated extraction, builds and evaluation, all source/model/raw hashes and output comparisons PASS. No evaluation-based changes to grounding rules. Raw per-row result codes/output hashes in results.json; complete derived test records retained privately on VPS.

## Resources and reproduction
VPS GCC 15.2.0, Python 3.14.4, #80 spaCy 3.8.21/en_core_web_sm 3.8.0 and NumPy 2.5.5. Native binary 73720 B, smoke RSS 4120 KiB. Vocabulary 300 B excludes code, parser, #80 weights/meta and all runtime state. Grounding process (training-derived adapter and all test sentences, cached) 5.46 s and peak 204028 KiB; not individual request latency or full simultaneous RSS. Native batches around .007-.009s per 1000 questions (varies), excludes grounding. No quality-matched speed claim. From root:
```sh
bash prototype/v2/discourse/run.sh /absolute/path/to/python /absolute/path/to/babi.tar.gz /absolute/path/to/semantics-model /absolute/path/to/output
```
Requires #80 model and feature artifacts for hashes in semantics/models.sha256. Data/source pins in frozen.txt, raw.sha256, discourse.py. The consolidated script was run to completion. Artifacts on VPS ii-v2-discourse-20261216. No raw corpus or model weights committed.

## Decision
GO for bounded sentence-to-sentence state binding as a research component; do not make learned SRL mandatory for this domain. Quality ceiling is currently grounding coverage (524 statements unrecognized by syntax, further 84 question refusals due to context invalidation; counts are distinct units). A hand-designed immediate-antecedent movement rule does not establish general discourse intelligence. Next evaluate richer document-level grounding and multi-event question answering on independent non-templated texts, separating role/sense, reference linking and reasoning accuracy. Keep scope explicit and avoid endless tuning on the same bAbI variants. V2-04 remains open; V2-07 external-model comparisons NOT RUN. Mass education/public release NO-GO.
