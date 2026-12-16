# II v2 — Adaptive Cognitive Architecture

Status: owner-approved research direction, 2026-12-15, [#72](https://github.com/Designersss/ii/issues/72). Supersedes v0.1 as the development priority, not a deletion of prior research. v0.1 at b3c4379fe53d1c62af67b0a2a3b9b538c0360c4a is a frozen comparison configuration. No claim of novelty or achieved general intelligence.

## Scientific hypothesis and falsification
A learned controller which selects and composes bounded solving methods, retrieves only relevant knowledge, verifies results, and acquires reusable skills may reach comparable quality at lower total compute/memory than a strong compact neural model with external memory/tools. No theoretical guarantee; improvements must survive independent tasks, strong baselines, equal coverage and full-system costs. If a simpler baseline matches/exceeds the design, simplify or replace it. Neural models including Transformers are valid replaceable components, not excluded by ideology. Do not equate exact formal operations with general intelligence.

## Related research (design precedents, not reproduced)
- Cognitive architectures: [A Standard Model of the Mind](https://doi.org/10.1609/aimag.v38i4.2744), [OpenCog Hyperon](https://arxiv.org/abs/2310.18318). Existing cognitive integration and shared knowledge representations; unresolved scalable acquisition/grounding/generalization.
- [The Bitter Lesson](http://www.incompleteideas.net/IncIdeas/BitterLesson.html): prioritize scalable learning/search over manually enumerating domain skills.
- [DreamCoder](https://arxiv.org/abs/2006.08381): reusable learned program abstractions; domain-constrained, not universal program synthesis.
- [AlphaGeometry](https://doi.org/10.1038/s41586-023-06747-5): learned hypothesis generation + formal deduction in geometry.
- [MuZero](https://doi.org/10.1038/s41586-020-03051-4), [DreamerV3](https://arxiv.org/abs/2301.04104): learned environment models/planning; no automatic transfer to general real-world prediction.
- [RETRO](https://arxiv.org/abs/2112.04426), [RAG](https://arxiv.org/abs/2005.11401), [HippoRAG](https://arxiv.org/abs/2405.14831): external retrieval and associative memory; count index, corpus and retrieval cost, not just model weights.
- [PRO-LONG](https://arxiv.org/abs/2607.20064), [OPINE-World](https://arxiv.org/abs/2607.01531), [Tiny Recursive Models](https://arxiv.org/abs/2510.04871): recent programmable memory, world-model hypothesis testing and repeated compact computation; check task/compute differences before extrapolating.
- [Switch Transformer](https://arxiv.org/abs/2101.03961), [RouteLLM](https://arxiv.org/abs/2406.18665), [FlashAttention](https://arxiv.org/abs/2205.14135): selective computation, learned routing, memory traffic; do not assume speedups multiply.
- [BEIR](https://arxiv.org/abs/2104.08663): strong lexical retrieval baseline and heterogeneous tasks. [Roaring](https://arxiv.org/abs/1402.6407) for suitable integer sets, [DiskANN](https://papers.nips.cc/paper/2019/hash/09853c7fb1d3f8ee67a61b6bf4a7f8e6-Abstract.html) as disk-resident search direction. Evaluate concrete implementations before adoption.
This is a selected bibliography from prior research discussion, not exhaustive systematic review or reproduced experiments; citations do not establish joint system superiority.

## Single cognitive cycle
1. Observe: normalize input into typed observations, context, uncertainty, candidate entity/goal bindings; preserve original input references. Learned semantic component is replaceable; no manual grammar treadmill.
2. Retrieve: exact ID/index first when applicable, lexical/graph/semantic candidates as needed. Bounded budget and source references.
3. Route: controller selects method(s), budget and stop condition using learned cost/success estimates; first simple deterministic baseline, then train/calibrate on development traces. Exact retrieval/computation, bounded logical inference, learned prediction, restricted program synthesis and combinations. No hidden oracle.
4. Execute: shared task state, explicit dependencies and resource accounting; candidate result or failure, not unchecked text.
5. Verify: independent calculation/proof where possible; source/time/contradiction checks for factual claims; probabilistic uncertainty for predictions. Return supported/refuted/conflict/unknown/budget-exhausted or calibrated candidate, not universal truth.
6. Respond: preserve evidence and distinguish inference from direct observation. No global memory writes in public runtime.
7. Laboratory learning: acquire candidate facts/skills/controller updates from permitted data and feedback, validate on separated tasks; promote versioned validated changes, retain prior version and invalidate dependent results. No public-dialogue training.

## Contracts (design, not implemented)
- Task: input reference, normalized goal, scope, valid time/as-of, constraints, deadline/operation/token/byte budget. Unknown semantics explicit.
- Knowledge: canonical entity IDs, typed relations/events, versioned positive/negative evidence, sources, validity and acquisition/withdrawal times; compact physical representations chosen by workload, never discard semantics silently.
- Method: capability signature, input/output type, estimated cost, bounded execution, result status, evidence/trace and measured cost; method-specific verifier. Dynamic learned policy cannot override scope or budget.
- Skill: versioned bounded IR/program/model reference, preconditions, output contract, dependencies, verification record, estimated cost; laboratory validation and rollback. Restricted executable representation, not arbitrary self-modifying native code.
- World model: state/action/observation hypothesis with predictive distribution, uncertainty and falsification; candidate updates in laboratory. No assumption one graph can represent every modality.
- Memory: working state, semantic and episodic records, procedures, optional learned associative index, provenance. Logical shared IDs rather than mandatory universal physical format.
- Verification: distinguish formal validity from source truth; signed evidence conflicts, unknown and abstention; measure answer coverage separately.
- Language-agnostic boundary: Rust candidate controller, existing C++20 kernels retained, Python research; choose implementations by measured quality/resource/call overhead. Versioned C ABI/FFI and bulk buffers only when needed; avoid copying and per-token IPC. No microservice-per-cognitive-component, no speculative dependency stack. CPU-first; acceleration optional.

## Reuse versus redesign
Reuse R04 entities/events, R07 temporal evidence, R10 persistence, previous exact native methods where contracts match; old P01/P02 and COGS/SLOG/bAbI remain baseline/regression, not primary development. Redesign controller and semantic grounding, learned skill acquisition and model of the world. Rust is a candidate, not proven faster than C++. Implement only mechanisms justified by benchmark failures.

## Stages
| ID | Deliverable |
|---|---|
| V2-01 | Architecture decision, contracts, frozen evaluation protocol (this document) |
| V2-02 | CPU A/B pilot partial; stronger full benchmark deferred until own prototype is ready |
| V2-03 | Native loop and first learned Rust routing integrated; heuristic retained, stronger evaluation pending |
| V2-04 | First bounded learned grounding integrated; raw coverage gate failed, remains active |
| V2-05 | Bounded induced RPN skills, validation/version/rollback integrated; broader acquisition open |
| V2-06 | Learned grid transitions and bounded planning integrated; general world model open |
| V2-07 | Independent end-to-end comparisons with A/B/C, ablations and external systems when authorized |
| V2-08 | Controlled multi-source education only after measured gates |
| V2-09 | Separate public read-only global service, isolated user context |

See [evaluation protocol](V2-EVALUATION.md) and [baseline pilot](../prototype/v2/baseline/README.md). Mass education and public release NO-GO. Architecture is a falsifiable hypothesis; owner-approved target is not a measured result.

V2-03 first native cycle: [report](../prototype/v2/core/README.md), #72. C++20 shared task/budget and verification, direct retrieval, forward/backward graph inference, bounded arithmetic; no pretrained LLM/Python runtime. 1143/1143 regression statuses/values, 18 controls and UBSan PASS. Fixed/adaptive logical units 6244/5687 (-8.92%); variable batch timing, no robust speed claim. 136832 B binary, 39016 B snapshot, 4336 KiB native smoke RSS. Static degree heuristic, not learned; next learned routing and independent evaluation. V2-02 strong B deferred until own prototype comparison, not completed. Mass NO-GO.

V2-03 learned routing: [report](../prototype/v2/routing/README.md), #72. Rust 1.100.1 optional native C ABI with C++20 shared solver; 4603 training traces, 4800 held-out synthetic graph queries (960 unseen family), 44 cells/885 B model. All full-budget statuses match; tight degree/learned 3658/3648 of 4800, full logical units 236812/236916, no learned advantage. Real projection CLI 841/841, original core 1143/1143, Rust 2 tests, C++ UBSan PASS. Hybrid unstripped binary 5494672 B, smoke RSS 4764 KiB vs standalone 4300 KiB. Retain simple default, hybrid optional; V2-04 own learned semantic representation next. Strong B and full independent evaluation open, mass NO-GO.

V2-04–06 integrated pilot: [report](../prototype/v2/integrated/README.md), #72. Native C++20 text-to-task classifier (74 demos, 295 features), three synthesized/versioned skills, learned world transitions (128 observations) and bounded planning. Final regression 346/369 (23 refusals), fresh generated 268/286 (18 refusals), no wrong there; 120/120 held-out synthetic map statuses/plans, 18+9 controls, UBSan PASS. Binary 235320 B, native smoke RSS 5120 KiB, model+dictionary 51930 B incl inactive revision. Entire raw SVAMP 0/1000 and GSM8K-test 0/1319, all refused. V2-04–06 first bounded integration only; raw natural-language gate failed, V2-07 other-model comparison NOT RUN. Next executable semantic learning from suitable real supervision, broader composition and independent coverage. Mass NO-GO.

V2-04 executable-program pilot: [report](../prototype/v2/programs/README.md), #72. 9574 native train examples from GSM8K/MathQA, dev 73/1442 best unfiltered; gate failed. Raw research candidates GSM8K 48/1319 and SVAMP 31/1000, 2090 wrong and 150 refusals; zero promoted. All model digests reproduced, 2319 integrated parity, 18+5 controls, integrated UBSan smoke PASS. Contextual semantic learning remains blocker; other-model comparison NOT RUN, mass NO-GO.

V2-04 contextual program research: [report](../prototype/v2/contextual/README.md), #72. Own 397473-param contextual tree model trained on 9608 examples, 8 CPU epochs. Dev 28/1442 vs prior lexical 73; hybrid .25 79/1442, oracle top32 289/1442. New MathQA test hash sample 512, 313 numeric scoreable: lexical/context/hybrid 113/82/115, oracle 131; not official MC metric. 8771 independent RPN replays, controls PASS; gate failed, no promotion or native port, no external-model comparison. Lab smoke RSS 352976 KiB. Next improve quantity/event/goal grounding and candidate coverage; mass NO-GO.

V2-04 quantity graph/inventory: [report](../prototype/v2/quantities/README.md), #72. 9608 train programs, 33206 quantity/48790 pair supervision; graph top128 oracle 578/1442, 52 exact; lexical+graph 88/1442 vs 73 baseline. Inventory + lexical+graph 91/1442; two fresh disjoint MathQA-dev samples, numeric scoreable 291 and 324: baseline vs graph rerank 101/102, baseline vs enriched 111/108. Gold pair signature ambiguous in 508/570 covered cases. 27778 independent RPN replay entries, 6 controls, both model files retrained byte-identical. Gate FAIL, no promotion or native port, no other-model comparison. Move to explicitly supervised cross-domain semantic grounding rather than further tuning reused math dev. Mass NO-GO.

V2-04 learned semantic roles + local evidence: [report](../prototype/v2/semantics/README.md), #72. UP English-EWT raw syntax via existing spaCy, own native-trained heads, 176815 predicate/407343 role examples. Held-out 2058 valid sentences: head-role F1 .486433→.682391, joint sense-role .434620→.599626; sense-frame F1 .754777→.742410. High precision .929041 at recall .075381. Local C++ hypothesis bridge 2058/2058 parity, 7198 edges, 780 joins, 15956 evidence checks, 12+5 controls, UBSan PASS. Both weight files retrained byte-identical; no full source reprepare. Native bridge isolated, no global promotion/default runtime change; actual semantic correctness limited, cross-sentence binding open. Other-model comparisons NOT RUN, mass NO-GO.

V2-04 cross-sentence binding: [report](../prototype/v2/discourse/README.md), #72. bAbI QA11/QA13 official test, train-informed bounded movement adapter, #80 frozen parser/roles. No-link 0/2000, syntax+native memory 1392/2000, role-gated 446/2000; exact supports for every correct answer, zero wrong, rest refused. Native verifies antecedent group/source IDs and current state, 6000 native/Python parity, 9 controls, UBSan and full run.sh reproduction PASS. No learned gate advantage; synthetic domain only, no default runtime/global promotion. Next independent non-templated document-level QA/grounding; V2-07 NOT RUN, mass NO-GO.

V2-04 real document QA diagnostic: [report](../prototype/v2/docqa/README.md), #72. HotpotQA distractor 200 train/100 validation fixed rows, simple vs learned retrieval with same answer head: both docs 36→52, support macro F1 48.49→54.85%, answer EM 9→13, joint EM 1→2. Learned comparison subset retrieval regresses (14→2/22 both docs); gold-support oracle only 18/100 exact. 200 source/score checks, weights/predictions reproduced byte-identically from fixed features; full feature regeneration not repeated. No promotion or native port, V2-07 external comparison NOT RUN, mass NO-GO. Next question-conditioned semantic relation/answer grounding and comparison reasoning.

V2-04 question-conditioned reasoning pilot: [report](../prototype/v2/reasonqa/README.md), #72. Frozen 200 train/100 reused dev/100 fresh HotpotQA validation (1200–1299). Both docs 55→65, comparison subset 10→21/23, support macro F1 52.04→55.57%, answer EM unchanged 10/100, joint 1→2. Date hypothesis dev 1/2 exact, heldout no applicable cases. 12 controls, 1800 repeated-config metric checks, weights/metrics/operations byte-identical replay from fixed features; no full feature regeneration. No promotion or native port, no external model comparison. Next explicit question decomposition and intermediate relation grounding supervision, not more ad hoc retrieval features. Mass NO-GO.
