# V2-04 — register-conditioned dynamic evidence retrieval (#72)

Parent fed1d8a5a3d69a881dfc49a06f8e9e46fa9b0a1c. Hypothesis: retrieve operands as a program executes, using evidence attached to completed registers to guide the next request. Inspired by [IRCoT, ACL 2023](https://aclanthology.org/2023.acl-long.557/) and [DyRRen, AAAI 2023](https://arxiv.org/abs/2211.12668); neither method reproduced. No LLM, new training, external internet search during inference, or default runtime changes.

## Mechanism
Reuse frozen #88 skeleton and operand weights, #87 pair weights and native rational executor. Within each top-three predicted shape, bind missing slots at each operation from the local report index (up to 100 candidates), retrieve five distinct unused numeric values per state, keep width-eight beam; compute and check each intermediate rational register immediately, prune invalid execution, retain source ancestry. Static sequential control uses same direct-pair ranking, retrieval and beam caps. Dynamic adds half the mean frozen direct-pair score against at most two ancestors of the referenced register when retrieving a new operand. This is a fixed heuristic transfer of learned pair evidence, not a trained relation model for registers. State stores intermediate value and ancestry; value validity affects subsequent execution, ancestry affects retrieval scores. No semantic unit conversion, new facts outside initial document index, iterative global knowledge search, or complete proof. Shared retrieval cap does not mean equal compute: dynamic adds pair evaluations. Frozen #88 decoder remains unchanged; sequential decoder differs in pruning/ranking order and is separately compared. Final top-eight candidates executed in existing native kernel. Independently compare every operation value and source span.

## Data and results
Reuse 150 previously exposed FinQA calibration questions sorted by hash of filename + question. No tuning on external sample. TAT-QA train pinned commit/hash and exact-question exclusion as #90; same hash seed and next disjoint positions 800:1000 after #90's first 800. 200 fresh questions, 84 numeric; no TAT-QA fit. Shared documents/near-duplicates not audited. Custom numeric tolerance/percent treatment as #88/#90, not official TAT-QA metric. Non-numeric external answers unscored. Separate diagnostic supplies annotated shape ONLY on all 57 reused FinQA calibration rows whose programs introduce a new source operand against a prior register. No gold values/evidence supplied; NOT raw end-to-end accuracy. Fixed configurations; no selection on external. Shape may be outside learned bank in diagnostic.

| Evaluation | Frozen #88 | Static sequential | Dynamic |
|---|---:|---:|---:|
| FinQA reused calibration correct / 150 |45|44|44|
| TAT-QA fresh numeric correct / 84 |12|12|12|
| TAT-QA numeric candidates / 84 |67|67|67|
| TAT-QA correct anywhere in beam / 84 |28|28|28|
| Gold-shape diagnostic correct / 57 |not run|14|15|
| Gold-shape diagnostic oracle / 57 |not run|23|22|

Raw static/dynamic selected records identical on both primary splits (0 gains, 0 losses). Only 72 and 5 register-ancestor retrieval requests in dynamic raw calibration/external; no selected answer contains such a request. Gold-shape diagnostic 505 such requests per mode and 57 selected programs with register retrieval; one net correct gain but oracle decreases one. Dynamic pair scores 22404 vs 10490 in this diagnostic, so no robust benefit; cost increase. Main limitation: learned planner rarely proposes/selects shapes with new operand after intermediate computation; even supplying shape leaves many wrong bindings. Do not claim improved general reasoning. No production promotion.

## Verification and reproduction
7596 candidate executions (including unsuccessful attempts), 16063 source span checks, 10633 intermediate register comparisons across primary modes and shape diagnostic, excluding repeat runs. Four arithmetic controls, frozen #88 SHA256 manifest PASS, external dynamic normal/UBSan native traces, score and record digest identical. Primary experiments rerun with identical recorded metrics, trace digests and counters; timings vary. Gold-shape diagnostic one run. Timing includes decoding and final native execution but not loading dataset/weights; no full resource benchmark. Python lab prototype, VPS existing environment NumPy 2.5.5, no native dynamic planner. No external model comparison or official scorer. No raw corpus or weights committed.

Reproduce with prior #88/#90 private artifacts and binaries:
```sh
OPENBLAS_NUM_THREADS=1 python prototype/v2/dynamic-evidence/retrieve.py FINQA_DATA JOINT_WORK MULTISTEP_WORK STEPCHECK_WORK OUTPUT
```
See #90 for pinned TAT-QA train input. Results include all counters, trace and record hashes. Next: improve learned compositional planner and explicit relation-conditioned source binding with supervision covering late operands, then compare against fixed baselines on fresh cases. Avoid repeated optimization of exposed slices. V2-04 remains open; V2-07 NOT RUN; mass education NO-GO.
