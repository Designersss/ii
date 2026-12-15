# SLOG-relative-gaps (R09/R10)

## Hypothesis and method
Extend the bounded relative-clause parser with subject gaps (active/passive) and recipient gaps using declarative reconstruction. Reinsert the head NP into candidate relative spans; require a compatible root event role, remove temporary head declaration, remap token indices, parse the residual main clause, check the head declaration and compose atoms. Enumerate bounded candidate boundaries for a single relative constituent, accept a unique resulting logical form; preserve previously accepted outputs. Maximum 128 tokens and bounded span search. Hand-designed procedure based on known SLOG structures, not acquired syntax. Questions are handled by the preceding experimental parser; new gaps are not integrated within question reconstruction.

## Reproduction
From repo root: bash experiments/SLOG-relative-gaps/run.sh /path/to/COGS /path/to/SLOG. Pinned COGS 165a7b669eade971fa47bf568a2e51925360fed8, SLOG 1c55df85006d58b842520c79dcb8e1b43df2836f. Frozen source and dataset hashes checked; fit only 24155 COGS train rows. Separate raw-sentence prediction and whitespace-normalized strict LF scoring; paired transitions. Six controls and py_compile PASS. Deterministic, no seed. VPS Python 3.14.4; hardware not newly measured. Known public splits and representative examples inspected; comparative regression, not independent holdout. Raw logs in results.txt. No evaluation corpus redistribution.

| Split | Baseline exact/wrong/refused | Gaps exact/wrong/refused |
|---|---|---|
| COGS gen |17505/11/3484|17505/11/3484|
| SLOG test |3237/3/806|3451/4/591|
| SLOG gen |12187/85/4728|13642/109/3249|

SLOG gen +1455 exact, +24 wrong, all changed predictions previously refusals. Test +214 exact, +1 wrong. RC_iobj_extracted 862/1000 exact, RC_modif_iobj 681/1000 exact with 24 wrong, RC_modif_subj 671/1000 exact. COGS gen unchanged. Diagnostic rerun of new gen errors found all 24 differ in atom content, not merely order or case; representative failure assigns the main-clause direct object to the relative clause, and misassigns head roles. Boundary/role ambiguity must be addressed; no claim that every error has identical cause. Existing 85 case-only mismatches remain. Strict gen exact 80.25%. Learned serialized state unchanged 468630 B; additional code/runtime not included. Fit 1.378 s/49524 KiB RSS; gen combined prediction batch 2390593871 ns/52816 KiB RSS, includes baseline and fallback/output buffers, not individual latency. No official scorer, fresh holdout, external strong baseline, unseen-role-shift challenge, or knowledge integration; NOT RUN.

## Decision
Retain as experimental variant; do not promote as unconditional replacement for preceding parser given new semantic errors. Next resolve competing constituent boundaries and lexical role/valency constraints on separate development material, then independent evaluation before integration. Mass education NO-GO. No new roadmap number or major architecture change.
