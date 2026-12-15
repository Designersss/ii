# SLOG-boundaries (R09/R10)

## Hypothesis and method
A prior relative-gap variant sometimes misses an alternative constituent boundary because the local declarative parser refuses an otherwise supported unary event. Restore the bounded determiner+noun+verb clause when train-derived surface/lemma evidence contains exactly one single role (agent or theme). Compare expand (restored alternatives) and frames (also reject a candidate local or residual clause when an observed verb has no matching event-role signature). Retain prior question/relative parser outputs; only re-evaluate the newer gap fallback. Evidence is derived from COGS train, not evaluation labels. Explicit grammar and restrictions are hand-designed; unseen valid frames may be rejected and frame support is not sufficient to establish meaning.

## Reproduction
From repo root: bash experiments/SLOG-boundaries/run.sh /path/to/COGS /path/to/SLOG. Pinned COGS 165a7b669eade971fa47bf568a2e51925360fed8, SLOG 1c55df85006d58b842520c79dcb8e1b43df2836f. Frozen source and dataset hashes checked; fit only COGS train 24155 rows. Separate raw-sentence prediction and whitespace-normalized strict LF scoring; paired transitions. Six controls and py_compile PASS. Deterministic, no seed. VPS Python 3.14.4; hardware not newly measured. Known public splits and representative failure examples inspected before this experiment: comparative regression, not independent holdout. Raw logs in results.txt. No evaluation corpus redistribution.

| Split | Baseline exact/wrong/refused | Expand | Frames |
|---|---|---|---|
| COGS gen |17505/11/3484|17505/11/3484|17505/11/3484|
| SLOG test |3451/4/591|3484/4/558|3547/4/495|
| SLOG gen |13642/109/3249|13794/97/3109|13890/90/3020|

Frames gen: +248 exact and -19 wrong net; paired 233 refused-to-exact, 15 wrong-to-exact, 8 wrong-to-refused, 4 refused-to-wrong, 1 wrong-to-different-wrong. No previously exact output changed in this run. Expand alone loses 13 prior exact outputs on test, showing restored alternatives can introduce refusal. Frames test adds 96 exact with unchanged wrong count. Gen case-only mismatches 85, remaining 5 non-case mismatches; no claim of semantic equivalence for case-only diagnostic. Frames RC_modif_iobj 817 exact/4 wrong/179 refused, RC_modif_subj 783 exact/1 wrong/216 refused, RC_iobj_extracted 862 exact/138 refused. Strict gen exact 81.71%. Learned serialized state unchanged 468630 B; additional code/runtime not included. Fit 1.333 s/49492 KiB RSS; gen combined three-variant prediction batch 4295921909 ns/78236 KiB RSS, includes multiple models, candidate search and output buffers, not individual latency. Official scorer, fresh holdout, external strong baseline, unseen-role-shift challenge and knowledge integration NOT RUN.

## Decision
Frames is the stronger measured experimental variant on these known splits, not universally validated. Preserve preceding variants for comparison. Next prioritize fresh independent evaluation and question-to-knowledge integration over optimizing public split scores. Mass education NO-GO. No new roadmap number or major architecture change.
