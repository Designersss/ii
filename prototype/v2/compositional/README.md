# V2-04 — grammar-constrained compositional register planner (#72)

Parent f838759f29abb0a8b52d251e9ae2691c1d3ff26c. Research only; no runtime promotion. Hypothesis: factorized learned operation and argument decoding can compose executable register plans outside a catalog of complete structures. Inspired by [Grammar-based Decoding for Improved Compositional Generalization in Semantic Parsing](https://aclanthology.org/2023.findings-acl.91/) and [PICARD](https://aclanthology.org/2021.emnlp-main.779/). Neither published model reproduced. No pretrained LLM or parser. This tests program shape, not grounded answer correctness.

## Method
Reuse #88's annotated FinQA program parser (five arithmetic/comparison operations, up to six operations and six abstract source-value slots, backward registers, fixed constant vocabulary). Treat equal literal values as a slot, so source identity is not represented. Native C++20 #80 trainer, 32768 hashed features per head, six epochs, deterministic seed 2026121521. Separate op and left/right argument models; argument head shared with role-specific context. Decode partial plans with grammar masks enforcing contiguous new slot IDs, backward references, terminal comparison, at least one source slot, bounded length. Beam 4, top 3 operators and top 2 choices per argument at each expansion, retain three completed candidates. Not unrestricted synthesis, exhaustive search or proof of meaning. First variant learns STOP and uses previous complete operation triple in context; always proposes a plan when legal even for unsupported inputs. Revised variant learns separate length head (0=unsupported, lengths 1..6), conditions step heads on proposed length, replaces previous triple by operation and operand-type features; search top three predicted nonzero lengths, score length log-probability plus mean token log-probability. Refuse when length head predicts 0. No claim score is calibrated. Comparator trained on exactly same fit data per variant: finite bank of up to 47 frequent shapes (min8) and OTHER, same original #88 question features. Structural model does not read bank predictions.

## Data and results
Pinned FinQA train via #86 hash. Keep previously exposed 581 calibration questions for comparative regression. Within remaining 5670 rows, withhold multi-operation shapes occurring 2..40 times by hash of canonical shape and seed 20261216-composition-v1, modulo3=0 for first, =1 for revised. Remove any exact normalized question overlap with heldout from fit. Initial fit 5473, 197 withheld rows / 33 structures; revised fit 5348, 321 withheld rows /45 structures. No heldout shape in corresponding fit, no exact normalized question overlap. The partitions are disjoint by shape, but the second partition may have been used for training first model, and prior project models saw these questions: structural generalization diagnostics, not globally new independent evaluation. Same source reports may occur across partitions. No gold at decoding. No use of official test or TAT-QA slices. The two variants differ in split AND method; compare each only against own baseline, not a paired improvement claim. Revised method motivated by first variant's length bias and memorization failure. Fixed decoding choices, no tuning on revised holdout.

| Calibration (581 total) | Initial bank | Initial compositional | Revised bank | Revised compositional |
|---|---:|---:|---:|---:|
| Exact top1 |341|345|342|347|
| Exact among top3 |378|424|379|415|
| Accepted |498|581|501|565|
| Exact multi-operation |110|108|112|109|
| Exact late-operand plans (57 gold) |2|5|2|7|

Initial structural holdout 197: bank/compositional top1 and top3 exact all zero; no novel top1 shapes. Revised structural holdout 321: bank 0 top1/top3; compositional 0 top1, 1 top3, 8 top1 predictions absent from fit (all wrong). Revised calibration has one novel top1 (wrong); unseen gold 76, zero recovered. Top3 coverage improves on reused calibration, top1 small gain at reduced accepted precision (347/565 vs342/501 revised); does not demonstrate reliable composition. Revised holdout 320 candidates, all wrong top1. No admission threshold or runtime promotion.

## Verification and reproducibility
7997 candidate plans across both variants and both splits (3722 initial, 4275 revised). Validate structural constraints, compile each with synthetic distinct values 2..7, compare final exact rational/boolean or unresolved status with independent Python replay; normal/UBSan native output byte-identical. Five grammar controls each. Synthetic literal execution only, not binding real operands, verifying intermediate semantics, or measuring final QA. Revised full split/feature/training/evaluation replay with rebuilt native trainer reproduced all weights, counts and record/trace digests except timing. Initial run not fully replayed. #88 frozen checksum manifest PASS. VPS Python/NumPy 2.5.5, GCC C++20. Revised compositional weights (7+29+7)*32768*4=5636096 B, bank weights separately 3932160 B; not whole system memory. Revised calibration combined evaluation 17.77s, holdout 12.04s incl execution/checks, one run, no per-query or quality-matched latency claim. No end-to-end answer accuracy or resource comparison.

Reproduce using pinned prior artifacts, existing rational and rational-ubsan binaries:
```sh
g++ -std=c++20 -O3 -Wall -Wextra -Werror prototype/v2/semantics/fit.cpp -o /tmp/ii-fit
OPENBLAS_NUM_THREADS=1 python prototype/v2/compositional/planner.py FINQA_DATA MULTISTEP_WORK OUTPUT /tmp/ii-fit
```
For initial variant use initial.py and separate OUTPUT. Only source and aggregate diagnostics committed. Raw corpus/weights remain private VPS.

## Decision
GO for isolated bounded structural decoding and evaluation tooling; NO-GO for reliable unseen composition or default runtime promotion. Do not equate syntactic validity with semantic correctness. Next prioritize explicit semantic relation/operand supervision and an integrated capability assessment rather than iterating the same sparse FinQA shape features. V2-04 open, V2-07 external comparison NOT RUN, mass education NO-GO.
