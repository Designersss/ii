# V2-03 — Rust learned portfolio routing

Base 63db5eb8b92e0a693ae64912811a104128ffa7a1, #72. Owner-approved technology-independent architecture. Experiment: learn which existing graph solver to choose from measured computation cost, then test on distinct graphs. No imported LLM, no Python at runtime, no user/global learning. Conceptual precedent: Rice's algorithm selection problem and SATzilla (https://arxiv.org/abs/1111.2249), and earlier R08.2. This is a simple bounded statistical policy, not SATzilla or a general learned reasoning system.

## Architecture
Native C++20 memory/evidence/solver remains shared and unchanged semantically. Added optional callback only at the existing route decision after direct lookup. Rust owns a small immutable model and its training procedure; a scalar C ABI exposes load/choose/free with opaque handle, C++ RAII lifetime and bounded input bytes, no per-query memory serialization or subprocess. Static linked runtime in one address space; original standalone C++ runtime remains available, no Rust runtime dependency required for it. Candidate integration, not replacement of default. Policy parse rejects invalid version, malformed/duplicate rows, overflow bounds, empty or oversized input. FFI assumes trusted caller-provided valid readable buffer and live handle; Rust test and C++ UBSan are not complete cross-language safety proof.

Rust 1.100.1 (20ddd0171 2026-11-25), cargo 1.100.1, installed official rustup-init with published SHA256 checked, minimal pinned toolchain in dedicated VPS workspace ii-rust-toolchain-20261215, no system PATH/config changes. Toolchain about 600 MiB on disk (development only). GCC 15.2.0; CPU AMD EPYC-Rome x86_64 VPS per prior inventory. Rust std statically linked, no external crates. C++ arithmetic/temporal verification semantics and budget preserved.

## Training and evaluation
Train on 40 synthetic graphs with 48 class nodes and 12 instance nodes, four families: sparse random, outgoing hubs, incoming hubs, chains with shortcuts; 120 queries each, seed 2026121501. For 4603 nondirect cases (197 direct skipped), execute forward and backward to obtain paired logical work costs. Independent Floyd transitive closure checks status. Learn empirical cost sums/count per (P31/P279, log2 bucket of subject outgoing degree, log2 bucket of target incoming P279 degree); choose smaller mean after >=8 observations, otherwise existing degree heuristic. Table has 44 occupied cells, 885 bytes; no answers or source IDs stored. Training is offline, no self-modifying programs or online policy updates. Trace SHA256 9fb3c3f9e404a70a830f88ea10d672603a5b7d3343087a0c1b827501d8ed4bae, model SHA256 84725b07842ebcbda0ef49243555ee62e1fa258b6527a1df0f63353b1570a9ef. Same generated traces and model reproduced byte for byte.

Separate test seed 2026121502, 40 graphs with 64 classes, five families, including 8 graphs of entirely unseen layered family (960 queries, subset of 4800). Compare always forward, always backward, existing degree heuristic, learned policy with budgets 1e6 and 64 units. Direct retrieval same for all. Report status against independent matrix oracle, supported vs unknown vs budget, measured logical work and latency including method and verification; logical units are not CPU cycles, routing/feature lookup and allocation overhead not completely metered. No tuning on evaluation labels. Timing one mixed-process ordered pass per strategy/task, repeat pilot and frozen run show same counts, no confidence intervals. Synthetic held-out topology is not external independent benchmark.

| Method | Full correct / 4800 | Full units | Tight correct / 4800 | Tight supported | Tight unknown | Tight budget |
|---|---:|---:|---:|---:|---:|---:|
| Forward | 4800 | 486883 | 2345 | 498 | 1847 | 2455 |
| Backward | 4800 | 323811 | 3255 | 592 | 2663 | 1545 |
| Degree heuristic | 4800 | 236812 | 3658 | 646 | 3012 | 1142 |
| Learned | 4800 | 236916 | 3648 | 643 | 3005 | 1152 |

Full 1466 supported, 3334 unknown per strategy, no wrong; tight no wrong among completed statuses. Learned reduces full units by ~51.34% vs forward, but is 104 units worse than degree (+0.044%); 10 fewer tight completions (3 fewer supported, 7 fewer unknown), 1093 more tight units. Full test degree/learned p50 760/840 ns, p95 12580/13311 ns, p99 23669/25570 ns in final frozen run; not robust proof of wall-time difference. Unseen layered family full units 24686/25346, tight both 831/960 correct; no learned advantage. On frozen real Wikidata projection (not training) all three CLI modes match 841/841 incl 688 direct, 52 inferred, 100 synthetic unknown, arithmetic smoke; degree and learned both 5085 knowledge logical units, forward 5642. Core callback regression unchanged 1143/1143 per original mode, 18 controls and C++ UBSan PASS (core/regression-routing.txt). Rust 2 unit tests, invalid policy CLI rejected; C++ UBSan on mixed binary passes, Rust library not sanitizer-instrumented. No independent generalization or LLM comparison.

## Resources
Final optimized hybrid unstripped main 5494672 B; snapshot 39016 B, model 885 B. Native hybrid smoke RSS 4764 KiB vs C++ smoke 4300 KiB (separate processes, same arithmetic task/snapshot; different builds); hybrid eval process RSS 5384 KiB includes synthetic sample and oracle. C++ standalone binary 136840 B. Statistically insufficient RAM/latency comparison, static standard library materially increases artifact size. No general full-system knowledge capacity/energy test. Trace collection RSS 4452 KiB / 0.05 s, training RSS 2340 KiB / rounded 0.00 s. Raw logs results.txt. No claims Rust language intrinsically faster/slower; no same-algorithm implementation in both languages benchmark. Initial compile conflict due to nested main macro resolved by generating embedded core with only entrypoint renamed; temporary output directories isolated across VPS tool calls, separate workspace for pilot, final run uses one temp directory.

## Reproduce
From repository root, activate pinned rustc 1.100.1 via rustup and g++ 15.2.
```sh
bash prototype/v2/routing/run.sh
bash prototype/v2/core/run.sh
bash prototype/v2/routing/build.sh /tmp/ii-hybrid
/tmp/ii-hybrid/main import experiments/R06-6d/projection.tsv /tmp/ii-hybrid.snapshot
printf 'calc 128 * 256 2\nexit\n' | /tmp/ii-hybrid/main learned /tmp/ii-hybrid.snapshot prototype/v2/routing/policy.tsv
```
ask PROPERTY SUBJECT OBJECT SCOPE VALID ASOF BUDGET, or calc A OP B BUDGET. Standalone core still works without Rust. Policy promotion is explicit laboratory action only.

## Decision
V2-03 first learned routing experiment complete, no advantage vs simple degree heuristic. Retain Rust component and ABI as optional replaceable research implementation, do not select by default or rewrite memory. Do not optimize synthetic policy endlessly. Next V2-04: own trainable semantic representation and grounding with separate education/evaluation data, connect to existing task interface; V2-05 broader acquired skill composition/verification, revisit learned routing only with richer tasks where necessary. Strong B, natural language generalization, full learning/world model, mass education and public release remain open/NO-GO.
