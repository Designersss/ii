# V2-04 — bounded independent-branch delegation (#72)

Parent 1febebd8815a9b752aaeaa44cb1cf363f01fd7ba. Hypothesis: coarse independent learned program branches benefit from a bounded process pool; preserve candidate scores, evidence, deterministic ordering and existing budget. Fine-grained native execution is not automatically worth parallelizing. No new learning, no gold at inference, no default runtime changes. Prior literature and pinned inputs: [multistep](../multistep/README.md). Parallel branch workers are specialized computational subagents, not autonomous LLM agents.

An earlier VPS-only pilot left logs but no recoverable source in its remote branch. It reported 293 branches, 1112 programs, serial 2.468s / delegated 1.731s median; small native jobs slower when parallel. Treat those observations as preliminary, not independently reproducible from this commit. This implementation is a separately tested reconstruction; it preserves the entire frozen multistep source and checksums. Independent branches use the same trained shape/slot/pair scores, each has the existing beam width 8, max 3 skeletons, and stable merge keeps top 8. Two Linux fork workers share inherited model pages read-only; inputs/results serialized, no recursive spawning, pool cap four. Fixed heuristic threshold 120 slot-candidate pairs (not optimized). No hard wall-clock deadline or fault isolation guarantees; process failure surfaces as exception. Serial remains default in frozen implementation.

## Measured regression, December 16, 2026
Existing exposed first 200 TAT-QA dev questions from #88, pinned by SHA256 in learn.external; no independent quality claim. Same frozen weights. VPS nproc=2, 7934 MiB visible RAM; Python/NumPy 2.5.5, OPENBLAS_NUM_THREADS=1. Three batch timings including process pool startup/shutdown per mode, not complete QA or per-request latency.
| Mode | Median seconds | Delegated / inline nonempty questions |
|---|---:|---:|
| Serial | 2.698379 | 0 / 139 |
| Delegate eligible branches | 1.928720 | 139 / 0 |
| Fixed adaptive threshold | 2.096904 | 49 / 90 |

All 200 candidate lists exactly equal frozen #88 implementation (scores, ordering, source tuples, compiled commands), for each run. 1112 candidate programs; normal and existing UBSan rational kernel traces byte-identical (4 controls PASS, trace SHA256 in results.json). Frozen multistep checksums PASS. Parallel speedup 1.40x vs this serial adapter; adaptive 1.29x; adaptive threshold not better than delegating all eligible coarse branches here. No memory/energy totals measured in final reconstruction. No new answer accuracy evidence; no native agent implementation, semantic unit validation, dynamic intermediate retrieval, global integration, or external-model comparison. Do not claim general speedup or resource superiority.

Reproduce on Linux with frozen #88 private artifacts (see multistep run.sh) and the existing rational and rational-ubsan binaries:
```sh
OPENBLAS_NUM_THREADS=1 python prototype/v2/agents/verify.py JOINT_WORK MULTISTEP_WORK /tmp/ii-agent-results.json
```
Timing values vary; parity and trace digest are deterministic. No raw corpus or weights committed. Next: semantic operand typing and intermediate-state-conditioned evidence verification, then fresh evaluation. Mass education NO-GO; V2-07 NOT RUN.
