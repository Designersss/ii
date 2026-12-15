# SLOG transfer (R09/R10)

## Protocol
External zero-shot evaluation of frozen COGS-roles baseline and COGS-role-consistency guard/repair. [SLOG paper](https://aclanthology.org/2023.emnlp-main.194/), [source](https://github.com/bingzhilee/SLOG/tree/1c55df85006d58b842520c79dcb8e1b43df2836f), MIT repository license. SLOG extends COGS with 17 structural generalization categories; not independent of COGS design or vocabulary, but separate external sentences. No SLOG training, tuning, or reading evaluation sentences before freeze. Fit only pinned COGS train (24155 rows). Evaluate SLOG COGS-LF test (4046) and generalization (17000) in full, using author-provided evaluation archive. Source commit and data blob hashes, frozen source hashes checked. Predictor gets sentences only, scorer gets annotations separately; normalized whitespace exact LF string match (not official scorer or semantic equivalence). Case-insensitive whitespace-normalized input overlap with COGS train: zero on both splits, all inputs unique within each split. Three scorer controls and py_compile PASS. Deterministic, no seed. VPS Python 3.14.4; hardware not newly measured. No test corpus redistribution.

## Results
| Split | Baseline exact/wrong/refused | Guard | Repair |
|---|---|---|---|
| test |2697/5/1344|2697/3/1346|2699/3/1344|
| gen |4676/81/12243|4676/80/12244|4677/80/12243|

Repair test 66.71%, gen 27.51% exact; three paired wrong-to-exact changes total, no previously exact output changed. 11/17 gen categories entirely refused (six question categories, three relative-clause categories, two center-embedding categories). Six remaining categories exact counts 632,593,933,877,857,785 of 1000 each. 69 of 80 residual wrong outputs are in PP_3 and PP_5-12; cannot infer their cause from aggregate counts (may involve LF ordering/indexing or actual meaning). See raw results.txt. Specific legitimate unseen-role-shift challenge still NOT RUN; external transfer here is not a comprehensive role-calibration evaluation.

Serialized learned state 468630 B; fit 1.420 s / 49632 KiB RSS. Gen baseline batch 493902957 ns, repair additional 62991241 ns; combined harness RSS 38772 KiB. No per-request latency, cold/concurrent profiling, official scorer, external strong baseline or memory integration; NOT RUN. No claim of superiority over other models.

## Decision
Mass education NO-GO. Structural generalization is primary blocker; study output-equivalence/PP errors and compositional syntax with explicit argument binding, questions and relative clauses. SLOG test/gen now exposed; further comparisons are regression, not fresh holdout. Use separate development material and reserve a new independent test for next architecture validation. No new roadmap number or architecture change approved.

## Reproduction
From repo root: bash experiments/SLOG-transfer/run.sh /path/to/COGS /path/to/SLOG. Both pinned Git repositories required; Python 3, GNU time, git and unzip. The evaluation archive uses the publicly documented password in SLOG README. Temporary data cleaned up; results logged in results.txt.
