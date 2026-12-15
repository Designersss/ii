# COGS roles (R09/R10)

## Hypothesis and method
Replace early ambiguity refusal with bounded comparison of template candidates using train-only evidence for surface verb, lemma and observed event-role signature. Choose a unique candidate only when every varying signature has exactly one observed signature supporting it. Preserve unambiguous outputs, including unseen role uses; no majority guess. Cap candidate instantiations and trie paths at 256. Narrow heuristic, not general lexical meaning; competing lemmas without evidence can still be discarded incorrectly. Reuses COGS-clauses, composition and pilot; their published references remain the methodological basis.

## Reproduction
From repo root: bash experiments/COGS-roles/run.sh /path/to/COGS. Pinned commit 165a7b669eade971fa47bf568a2e51925360fed8; four split blob hashes checked. Source hashes frozen before evaluation. Fit only 24155 train rows; 161 role bindings. Deterministic, no seed. Predictor reads raw sentences only; separate strict string LF scorer. VPS Python 3.14.4; hardware not newly measured. Six controls and py_compile PASS. Raw logs: results.txt. Public splits already studied, not independent holdout; previous baseline results reused.

| Mode | Dev exact/wrong/refused | Test exact/wrong/refused | Gen exact/wrong/refused |
|---|---|---|---|
| Clause baseline |2683/2/315|2687/2/311|16227/58/4715|
| Role resolution |2781/2/217|2789/2/209|17458/58/3484|

Gen +1231 exact, aggregate wrong unchanged (not paired identity evidence). CP recursion 659/1000; subject PP 831/1000; PP recursion 985/1000. Three role-transfer categories retain 55 of 58 errors. State 468630 B vs 459354 B (+2.02%). Fit 1.311 s/49612 KiB peak RSS; gen batch 690020210 ns/21000, 34160 KiB peak RSS; prior batch 624320242 ns. Batch average is not request latency. No cold/concurrent profiling, no official scorer, external strong baseline, independent corpus or memory integration; NOT RUN.

## Decision
GO for bounded research, retain baseline and refusal when ambiguous. Next independent evaluation and role-transfer analysis, then grounding/integration. Mass education NO-GO. No new roadmap number or architecture change.
