# COGS role consistency (R09/R10)

## Diagnostic and hypothesis
After COGS-roles (#58), diagnostic inspection of all 58 incorrect gen predictions found only event-role signature mismatches with matching event positions and lemmas. 47 outputs contradict the only observed single agent/theme role for their surface verb and lemma; 11 retain roles already observed in training. This is post-hoc exploratory analysis on known public splits, not independent evaluation. Hypothesis: check single-role output against existing training evidence, retaining absent and ambiguous evidence unchanged. Compare guard (abstention) and repair (substitution of the uniquely observed role). Multi-role events unchanged. This is a bounded heuristic, not general semantic verification; an unseen construction can legitimately violate the learned prior.

## Reproduction
From repo root: bash experiments/COGS-role-consistency/run.sh /path/to/COGS. Pinned 165a7b669eade971fa47bf568a2e51925360fed8; four data blob hashes and frozen source hashes checked. Fit only 24155 train rows; no seed, deterministic. Raw sentences only during prediction; separate strict string LF scorer with paired outcome transitions. Nine controls and py_compile PASS. VPS Python 3.14.4; hardware not newly measured. Raw logs: results.txt. Baseline recomputed only to obtain paired outputs for new ablations; aggregate counts reproduce #58.

| Split | Baseline exact/wrong/refused | Guard | Repair |
|---|---|---|---|
| dev |2781/2/217|2781/0/219|2783/0/217|
| test |2789/2/209|2789/0/211|2791/0/209|
| gen |17458/58/3484|17458/11/3531|17505/11/3484|

Repair: all 47 changed gen outputs wrong to exact, no previously exact outputs changed. 83.36% gen strict exact, 81.03% fewer wrong. Guard converts those 47 wrong to refusals. Remaining 11 require other evidence. Serialized state remains 468630 B. Gen baseline batch 659231497 ns; repair additional 152153199 ns (+23.08%); guard additional 140478818 ns. Combined prediction harness RSS 48156 KiB, not isolated single-mode footprint; fit RSS 49556 KiB. No official scorer, external strong baseline, independent holdout, memory integration, cold/concurrent profiling; NOT RUN.

## Decision
Keep repair and guard as experimental variants; no production adoption or universal correctness claim. Freeze before independent evaluation, including unseen legitimate role shifts and ambiguous/missing evidence. Continue independent evaluation then grounding/integration. Mass education NO-GO.
