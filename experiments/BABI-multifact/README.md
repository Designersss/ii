# BABI-multifact (R09/R10)

## Hypothesis and implementation
Combine two temporally relevant event facts to infer an object's location. Reuse unchanged R04.1 entities, R04.4 events and R07.1 evidence. A bounded native replay builds person location and held/placed object state from movement, pickup and drop events. For a held object use the holder's latest active movement; for a dropped object use the drop-time location. Return both source line IDs. A separate backward search verifies latest eligible item action, movement, value, evidence activity and source identity. Withdrawal triggers a new replay at the requested as-of time; old proof is rejected when no longer valid. This is a manually designed domain-specific state-transition rule, not learned general reasoning. Not integrated with the preceding transfer snapshot format, R07.3 generic signed-rule DAG, or COGS parser; direct conflicting observations and arbitrary multi-hop chains remain untested.

## Protocol
External bAbI v1.2 English QA2 (two supporting facts), [dataset](https://huggingface.co/datasets/facebook/babi_qa), archive https://s3.amazonaws.com/text-datasets/babi_tasks_1-20_v1-2.tar.gz SHA256 84f5296ab9a1ad0dc9464e08c491d65cd08830fca3acae9ab86f75e0fb81573c, CC BY 3.0 Facebook Inc. Inspect training patterns only, derive three vocabulary sets from training statements (4 people, 6 places, 3 items), manually implement surface pattern grounding. Freeze code before test extraction. No test tuning, no answer or supporting ID passed to executor; corpus story boundaries and query indicators supplied. Train/test hashes recorded. Score full 1000 test questions and exact support-ID sets. Independent Python state-update baseline receives same grounded frames; paired comparison of answers and source IDs. This is a fresh downstream synthetic test, train-informed domain adapter, not general raw-language zero-shot or independently learned grammar. No corpus redistributed.

## Results
| Metric | Result |
|---|---:|
| Parsed test facts |4398|
| Parsed test questions |1000|
| Exact / wrong / refused |1000 / 0 / 0|
| Gold support sets exact |1000/1000|
| Native/Python baseline paired identity |1000/1000|
| Internal proof checks |1000/1000|
| Native controls |12/12 PASS|
| UBSan |PASS|

Controls cover historical state, carried and dropped item, stale and forged proof, withdrawal and historical revision, fresh proof, scope isolation and unknown/missing location. UBSan output identical. No contradiction test or new persistent snapshot integration. Baseline parity, no superiority demonstrated. No claim about arbitrary narratives, general reasoning or unrestricted natural language.

## Resources and reproduction
VPS GCC 15.2.0, Python 3.14.4 (hardware not newly measured). Native C++20 -O2 -Wall -Wextra -Werror, UBSan. Query+verification p50/p95/p99 5410/11300/25061 ns, one warm batch; peak native RSS 4172 KiB, executable 115960 B. Python baseline RSS 16408 KiB, elapsed 0.05 s including I/O/runtime; native elapsed 0.01 s rounded; not equivalent latency benchmarks or full pipeline performance. Serialized vocabulary 136 B excludes manual grammar, native structures and source data. From repo root: bash experiments/BABI-multifact/run.sh /path/to/babi.tar.gz. Requires Python 3, GNU time and GCC C++20 with UBSan; frozen hashes and raw results recorded. Deterministic, no seed.

## Decision
GO for bounded multi-fact reasoning research. Next check longer chains, conflicting evidence, persistence across event types and language integration; use fresh test before claiming broader generalization. Native full core, independent raw language/role-shift validation, strong external baselines remain open. No new roadmap number or substantial architecture change. Mass education NO-GO.
