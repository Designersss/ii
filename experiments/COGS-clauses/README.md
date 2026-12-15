# COGS-clauses — bounded clausal composition and role evidence (R09/R10)

Base 97061053488ce96a5c3b3b303fc355f654b7d4cf, #44/#49. Hypothesis: learned surface/subject bindings for clausal complements allow deeper composition; requiring evidence of single-argument roles may reduce unsupported interpretations. Prior [COGS-pilot](../COGS-pilot/README.md) and [COGS-composition](../COGS-composition/README.md) established limitations. Published [COGS](https://aclanthology.org/2020.emnlp-main.731/) and [SLOG](https://aclanthology.org/2023.emnlp-main.194/) research references, not reproduced external systems.

## Method
Pinned COGS commit 165a7b669eade971fa47bf568a2e51925360fed8, all four split blob hashes checked. Fit only 24155 train rows, reuses unchanged prior code, 40 prefix bindings from observed simple nominal/proper-name subjects with verb + that and agent/ccomp LF roles; 84 lemmas with observed single-argument agent/theme, 20 ambiguous. Hand-designed clausal construction: on failed non-ambiguous prior parse, split on that; accept only observed prefix patterns and known subjects; parse final clause through existing model; shift positional LF indices, link prefix events, order atoms. Root assumed earliest event. Bounded fallback 128 tokens/16 complements. Not general learned recursive syntax, not unrestricted attachment/meaning, no truth assessment or grounding. Optional guard rejects single argument output roles absent from train observations; does not disambiguate roles with conflicting evidence. Both variants frozen before evaluation. No seed, deterministic. Separate predictor raw text only and unchanged strict string LF scorer with labels/categories. All splits evaluated, no tuning afterward. Public dev/test/gen known from earlier reports; comparative regression, not independent holdout. Previous counts reused, no previous confirmed run repeated solely for comparison.

## Results
| Mode | Dev exact/wrong/refused | Test exact/wrong/refused | Gen exact/wrong/refused |
|---|---|---|---|
| Prior nominal composition |2654/2/344|2659/2/339|15383/58/5559|
| Clausal composition |2683/2/315|2687/2/311|16227/58/4715|
| Clausal + role guard |2683/2/315|2687/1/312|15018/22/5960|

Denominators dev/test 3000 each, gen 21000. Clause gen 77.27% (+844 exact with same wrong count); CP recursion 629/1000 exact, 0 wrong; PP recursion 985/1000 and subject PP 756/1000. All 21 breakdowns logged. Guard removes 36 wrong and 1209 correct, overall gen 71.51%; test removes one error without losing exact. In particular prim_to_inf_arg 1000 -> 0 exact under guard: prior evidence absent is not necessarily false; guard over-refuses unseen role uses and does not resolve genuine lexical ambiguity. Do not select blanket guard as default on these results; retain clause mode as coverage baseline and guard as measured conservative ablation, not an external validation of safety. Six toy controls PASS (exact two-layer composition, eight links count, unknown subject, missing clause, 17-link refusal, forced role mismatch); py_compile PASS. Eight-link test only checks link count, not all semantic atoms. No independent corpus, official scorer/strong parsers/LLMs NOT RUN. No memory integration.

## Resources
VPS Python 3.14.4, x86_64 AMD EPYC-Rome. JSON state 459354 B vs 456533 B (+2821 B, ~0.62%); includes prior duplicate lexicon and learned prefix/role data; not whole architecture or runtime trie. Fit 1121472733 ns /49752 KiB peak RSS, includes intermediate memo. Test clause batch 58500243 ns/3000 and RSS 22076 KiB; gen clause batch 624320242 ns/21000, RSS 33356 KiB. Guard gen 759095125 ns, RSS 33104 KiB. Batch timer excludes load/write, one run, no per-request/cold/concurrent/energy profile.

## Reproduce
From II root: bash experiments/COGS-clauses/run.sh /path/to/COGS (pinned commit, no checkout needed). Python 3, GNU time and git. Source hashes, results in results.txt; temporary state and predictions removed; no corpus redistribution. Compare counts, not times.

## Decision
GO bounded follow-up: semantic role evidence with ambiguity-aware candidate comparison rather than blanket refusal, fresh controlled tests and truly independent evaluation. Mass education NO-GO. Grounding and integration open. No new roadmap number or architecture change.
