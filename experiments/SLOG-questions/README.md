# SLOG-questions (R09/R10)

## Hypothesis and method
Bounded compositional wh-question parsing by declarative reconstruction with a fresh known proper-name or nominal placeholder. Reuse the frozen COGS lexical/role evidence and SLOG-relative parser. Restore original token positions, replace the placeholder argument with the query variable ?, validate its role, remove its temporary declaration, and accept only a unique output across successful candidates. For did-questions use observed verb forms and bounded insertion at the object gap; for subject questions replace the wh-word with the placeholder. Hand-designed procedure, not acquired syntax. Restricted to who/what, bounded candidate forms and token lengths. Does not execute a knowledge query or guarantee semantic correctness. Initial control failed due to a malformed regex in event ordering; corrected before source freeze and evaluation.

## Reproduction
From repo root: bash experiments/SLOG-questions/run.sh /path/to/COGS /path/to/SLOG. Pinned COGS 165a7b669eade971fa47bf568a2e51925360fed8, SLOG 1c55df85006d58b842520c79dcb8e1b43df2836f; frozen source and dataset hashes checked. Fit only COGS train 24155 rows. Raw sentences only during prediction; separate whitespace-normalized strict LF scorer, paired transitions and case-only diagnostic. Six controls and py_compile PASS. Deterministic, no seed. VPS Python 3.14.4; hardware not newly measured. Known public splits exposed previously; comparative regression, not independent holdout. Raw logs in results.txt. No evaluation corpus redistribution.

| Split | Baseline exact/wrong/refused | Questions exact/wrong/refused |
|---|---|---|
| COGS gen |17505/11/3484|17505/11/3484|
| SLOG test |2947/3/1096|3237/3/806|
| SLOG gen |7436/80/9484|12187/85/4728|

Gen +4751 exact, five new strict mismatches (case-only); no previously accepted outputs changed. 71.69% exact, 12272/17000 case-insensitive diagnostic matches. Simple test wh-questions 290/290; gen direct object 1000/1000, indirect object 1000/1000, long movement 426/1000, modified NPs 568/1000, active subject 828/1000, passive subject 929/1000. All 85 strict gen mismatches case-only, not proof of semantic equivalence. Learned serialized state 468630 B unchanged; additional parser code/runtime memory excluded. Fit 1.279 s/49388 KiB RSS; gen combined prediction batch 1881265982 ns/51164 KiB RSS, includes baseline and fallback/output buffers, not per-request latency. Official scorer, independent validation, strong external baseline, specific unseen-role-shift challenge and knowledge integration NOT RUN.

## Decision
GO bounded follow-up: remaining question and relative gap structures, then independent evaluation and explicit query-to-knowledge integration. Mass education NO-GO. No new roadmap number or major architecture change.
