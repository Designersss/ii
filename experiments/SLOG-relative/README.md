# SLOG-relative (R09/R10)

## Diagnostic and hypothesis
SLOG-transfer repair had 80 strict LF mismatches on gen; paired diagnostic on the frozen model found all 80 differ only in letter case (e.g. TV/tv). Case-insensitive match is a secondary diagnostic, not semantic equivalence or official scoring. Main blocker is coverage. Study recursive object-gap relative clauses and explicit participant binding, inspired by the SLOG training grammar and published benchmark ([paper](https://aclanthology.org/2023.emnlp-main.194/)). The bounded grammar is hand-designed, not autonomously acquired.

## Method
Reuse frozen COGS-only lexical and role evidence. On refusal, recursively recognize determiner+noun+that+NP+transitive verb, with embedded nominal clauses; require uniquely supported agent/theme verb lemma. Remove relative-clause spans, parse the reduced sentence using the existing pipeline, remap indices, verify head declarations and compose nmod/agent/theme atoms. Preserve all prior accepted outputs. Bound input to 128 tokens and recursion to 16. No additional learned state, no SLOG training; SLOG train examples inspected for structural conventions. Does not cover arbitrary attachment, subject gaps, prepositional gaps, questions, or unrestricted recursion. Not a complete syntactic parser.

## Reproduction
From repo root: bash experiments/SLOG-relative/run.sh /path/to/COGS /path/to/SLOG. Pinned COGS 165a7b669eade971fa47bf568a2e51925360fed8, SLOG 1c55df85006d58b842520c79dcb8e1b43df2836f; frozen source and dataset hashes checked. Fit only COGS train 24155 rows. Raw sentences only during prediction; separate whitespace-normalized strict LF scorer, with paired transitions and case-only diagnostic. Seven controls and py_compile PASS. Deterministic, no seed. VPS Python 3.14.4; hardware not newly measured. Known COGS/SLOG splits already exposed; comparative regression, not independent holdout. Raw logs in results.txt. No evaluation corpus redistribution.

| Split | Baseline exact/wrong/refused | Relative exact/wrong/refused |
|---|---|---|
| COGS gen |17505/11/3484|17505/11/3484|
| SLOG test |2699/3/1344|2947/3/1096|
| SLOG gen |4677/80/12243|7436/80/9484|

SLOG gen +2759 exact (27.51% to 43.74%), all paired refusal-to-exact; test +248 exact. Center_embed_3 and center_embed_5-12 each 1000/1000 exact; RC_modif_iobj 431/1000, RC_modif_subj 328/1000. COGS gen unchanged. All 80 remaining strict gen mismatches case-only, but strict score retained; 7516/17000 case-insensitive matches. Questions and RC_iobj_extracted still 0 coverage. Learned state 468630 B unchanged; additional parser code and runtime structures not included in that count. Fit 1.521 s/49520 KiB peak RSS; SLOG gen combined prediction batch 937495462 ns/46192 KiB (includes baseline, fallback, output buffers; not isolated latency or equal-resource comparison). No official scorer, strong external baseline, independent holdout, memory integration or specific unseen-role-shift challenge; NOT RUN.

## Decision
GO for bounded syntax research: prioritize gap binding for questions and indirect-object relatives, then independent evaluation before integration. No new roadmap number, no major architecture change. Mass education NO-GO.
