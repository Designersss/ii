# V2-04 | Temporal event ordering on TORQUE (#72)

Hypothesis. Explicit before/after edges and verified paths can improve
question-conditioned event selection on new natural-language passages.
The experiment uses [TORQUE](https://aclanthology.org/2020.emnlp-main.88/)
(Ning et al., EMNLP 2020). The paper reports macro F1, exact match and
contrast consistency. Our strict character-span F1/EM on a question-type
subset is a local diagnostic. It does not reproduce the official full
benchmark or the published models.

## Data

Official public repository
[qiangning/TORQUE-dataset](https://github.com/qiangning/TORQUE-dataset)
commit ab27019cc6a317fde3c879900499f02acce8b16d.
Train and labeled dev files pinned by SHA256 in prepare.py. Test
annotations are unavailable. Repository license Apache 2.0; underlying
passage text and question annotations stay outside Git.

Select only questions containing exactly one word before or after.
Questions need not actually denote a simple temporal relation.
Deduplicate training by passage ID and question text, taking the first
annotation. Partition by document hash modulo 5 and exclude all dev
document IDs and exact normalized passage matches. Hash-order take
400 fit passages (2446 questions), 100 calibration passages (599).
Dev contains 145 passages (849 targeted questions). Seed
II-event-order-20261216-v1; manifest SHA256
2d5fce0b863d043ed0edcbe829b46825a2f137323e0f7b87b5f963ca0ef1abf1.
Fresh sample after initial dev exposure consists of 150 previously unused
training-source passages (885 questions), hashed with a separate prefix,
excluding all fit/cal/dev document identities and normalized passage texts.
Fresh manifest SHA256 6ee502a5ac97458786276b92400e93d2e38999a844243a6d7fd82ff9d0cdeb4b.
It is an internal heldout sample from the train corpus, not an official
test split. Same corpus family for both evaluations.

## Method

* Use spaCy 3.8.21/en_core_web_sm 3.8.0 for raw passage/question syntax.
  Every non-space, non-punctuation token is a candidate answer span.
  Match a single after/before question anchor by unique predicate/noun
  lemma. Repeated mentions are ambiguous and cannot silently be merged.
* Build directed earlier-to-later edges only from syntactically attached
  before/after subordinate clauses and prepositional objects. Require event
  part of speech; reject local negation and cyclic order graphs. Each edge
  records the cue token and both event token IDs. BFS composes shortest
  paths; a checker verifies every edge against the syntax, direction,
  endpoints and no repeated node. This establishes consistency with a
  grounded syntactic hypothesis only, not event occurrence or real truth.
* Reuse the native hashed linear trainer from #80/#95, six epochs,
  32768x2 float32 weights. Train a lexical/syntax baseline and the same
  candidate model with graph-path direction and length features. The two
  heads receive identical annotated token rows and source evidence.
  Train positives 5097, negatives 114655. Select each threshold by maximum
  macro F1 on calibration, ties by exact match then larger threshold.
  Evaluate left/right surface order and explicit graph-only direct/reachable
  answer sets as separate simple baselines. Graph-only no-path abstentions
  count as zero F1/EM, including when gold is empty.
* After observing collapsed empty predictions, add a deterministic
  negative downsample (keep BLAKE2s-assigned 1/5 negatives, all positives)
  trained on the same fit rows (28172 rows total). Threshold still chosen
  only on calibration. Original dev is an exposed regression for this
  variant. Use the untouched fresh documents for independent evaluation.
* Gold answer span offsets are validated against the original text at
  preparation, never supplied to anchor or graph extraction or candidate
  prediction. Strict span-set macro F1, EM, answer span recall and empty
  predictions reported. Empty prediction is a legitimate answer for the
  learned models, distinct from graph-only abstention.

## Results

| Method | Dev F1 | Dev EM /849 | Fresh F1 | Fresh EM /885 |
|---|---:|---:|---:|---:|
| Always empty | 21.67% | 184 | 24.75% | 219 |
| Surface position | 8.95% | 0 | 9.53% | 0 |
| Explicit graph direct/closure | 1.13% | 2 | 1.56% | 6 |
| Lexical/syntax | 22.56% | 174 | 24.97% | 203 |
| Lexical/syntax + graph | 23.41% | 178 | 25.49% | 205 |
| Balanced lexical/syntax | 20.92% | 176 | 24.87% | 217 |
| Balanced lexical/syntax + graph | 21.58% | 158 | 25.00% | 194 |

Only about 4–5% macro F1 on nonempty-answer questions for the
unbalanced graph model. Balanced graph fresh nonempty F1 5.60%, but
overall F1 falls. On dev graph minus baseline +0.85 percentage points,
paired document bootstrap 95% interval +0.21 to +1.61 points. Fresh
graph minus baseline +0.52 points, interval -0.43 to +1.45.
No robust independent improvement. Always-empty beats all learned EM
on fresh. Do not equate macro F1 with useful answer accuracy.

Dev unique anchors 612/849, any explicit edge 196/849, reachable
answer candidates on 23/849 questions. Fresh anchor 656/885,
reachable candidates 32/885. Candidate token spans cover 1921/1928
dev gold spans and 1821/1832 fresh spans. No multi-step reachable
question in either natural-language slice. Direct and closure scores
are identical. Thus the main bottleneck is grounded event relation
and answer learning rather than graph search.

## Controls and resources

Seven graph/anchor controls plus six separate raw authored controls
(positive chains, before/after direction, partial proof tampering,
unrelated events and ambiguous repeated mention). Example "Alice left
before Bob arrived before Carol called" yields a two-edge path from
leaving to calling. Shortened and reversed proofs rejected. These
demonstrate the bounded mechanism only. Four weight replays match
byte for byte; original dev prediction digests and metrics repeated
by the second evaluator; full balanced evaluation replay is byte-identical. CPU AMD EPYC-Rome, 2 visible CPUs,
OPENBLAS_NUM_THREADS=1, existing GCC-built trainer. Each trained
weight array 262144 B, excludes parser, corpus and runtime state.
Full first evaluation 36.04 s, peak RSS 397332 KiB; balance experiment
35.07 s, peak RSS 303636 KiB. These are batch run costs including
feature extraction/training and scoring, not request latency.

## Reproduction

Set DATA to the pinned TORQUE repository's data directory, W to scratch
output, PY to the #80 Python environment, TRAINER to a rebuilt #95/#80
trainer. Use no external models for inference.

```sh
set -eu
D=prototype/v2/event-order
g++ -std=c++20 -O3 -Wall -Wextra -Werror prototype/v2/semantics/fit.cpp -o "$TRAINER"
python3 "$D/prepare.py" "$DATA" "$W"
export OPENBLAS_NUM_THREADS=1
"$PY" "$D/evaluate.py" "$W" "$TRAINER"
python3 "$D/fresh.py" "$DATA" "$W"
"$PY" "$D/balance.py" "$W" "$TRAINER"
"$PY" "$D/chain_probe.py"
cmp "$D/results.json" "$W/results.json"
cmp "$D/balanced-results.json" "$W/balanced-results.json"
```

[Initial results](results.json), [balanced and fresh metrics](balanced-results.json),
[initial resources](resources.txt), [balanced resources](balanced-resources.txt).

## Decision

Retain the graph/path checker as an isolated research component. NO-GO
for general multi-event reasoning or default inference. Next learn
event detection and temporal relations under direct event-pair
supervision, with explicit ambiguity handling and independent evaluation
before using the graph in the main cycle. V2-07 NOT RUN; external-model
comparison and mass education NO-GO.
