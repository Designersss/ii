# BABI-event-memory (R09/R10)

## Hypothesis and protocol
Connect learned semantic parsing to a bounded in-memory event index, query variables and supporting source IDs. Use a fresh external downstream QA task, bAbI v1.2 English QA5 (three-argument relations, synthetic stories). [Dataset](https://huggingface.co/datasets/facebook/babi_qa), [task project](https://github.com/facebookarchive/bAbI-tasks), archive https://s3.amazonaws.com/text-datasets/babi_tasks_1-20_v1-2.tar.gz SHA256 84f5296ab9a1ad0dc9464e08c491d65cd08830fca3acae9ab86f75e0fb81573c. Archive LICENSE: CC BY 3.0, Facebook Inc. No corpus redistributed. QA5 train examples and grammar inspected; test not inspected before source freeze. COGS parser fit on pinned COGS train only (165a7b669eade971fa47bf568a2e51925360fed8, 24155 rows). Compare (1) frozen raw-language parser after punctuation normalization, (2) adapter using injective lexical substitution to known COGS symbols, three manually specified transfer verb aliases and one manual received-question adapter, and (3) simple regex-based domain baseline with the same memory. Adapter vocabulary derived from 870 recognized transfer statements in bAbI train, not test. Training labels not used. All 1000 QA5 test questions scored, test gold answers and support IDs separated from prediction inputs; story boundaries and question indicators supplied by corpus. Not a zero-shot result for adapted mode. No tuning on test in this experiment.

## Implementation
Extract only a single give/hand/pass event with complete agent/theme/recipient roles, lexicalize noun declarations and reject unbound or unsupported structures. Store facts with original line ID in a per-story memory; reset across stories. Match one query variable against latest compatible transfer, independently enumerate eligible IDs to check answer and latest source. This verifies consistency with parsed memory, not truth of source or full narrative understanding. Unsupported statements ignored (assumes QA5 transfer-only semantics), no general coreference, temporal reasoning, contradiction handling, persistent memory, or integration with existing C++ core. Direct baseline uses explicit limited patterns. An initial control failure exposed that the existing LF event regex did not accept the question variable; corrected before freeze. Ten controls and py_compile PASS.

## Results
| Mode | Parsed facts /5290 | Parsed questions /1000 | Exact | Wrong | Refused | Supporting ID match |
|---|---:|---:|---:|---:|---:|---:|
| Frozen |0|0|0|0|1000|0|
| Adapted |850|822|820|2|178|820|
| Direct baseline |850|822|820|2|178|820|

Adapted and direct both 82% case-insensitive answer exact; support ID matches for 820 of 822 answered, two mismatches. Aggregate parity, no advantage demonstrated (paired identity not separately logged). All 1000 evaluated; 4440 facts skipped by adapter. External QA test distinct from COGS/SLOG, but synthetic and train-adapted. This does not close independent raw-language or unseen-role-shift gates. No formal independent proof verification, official scorer, LLM baseline, general persistent memory or native integration. Frozen raw-language transfer fails. No claim of superiority.

## Resources and reproduction
From repo root: bash experiments/BABI-event-memory/run.sh /path/to/COGS /path/to/babi.tar.gz. Archive and COGS blob hashes and frozen source hashes checked. Train/test file hashes in results.txt. Python 3.14.4 VPS; hardware not newly measured. Deterministic, no seed. Serialized parser + adapter state 468823 B (prior parser 468630 B; not event memory or full runtime footprint). Fit peak RSS 50068 KiB; combined three-mode pipeline 648022721 ns and 37332 KiB RSS, includes fact parsing, memory matching, consistency checks and result serialization, not separate mode latency. Test labels only in scorer. Raw aggregate log results.txt.

## Decision
GO for bounded research into query grounding, external language coverage, event memory, and connection to native memory/reasoning with checked evidence. Diagnose missing query structures and two answer errors without claiming new independent evaluation on this now-exposed test. Simple domain baseline remains equal; improve generalization rather than chase one benchmark. Mass education NO-GO. No new roadmap number or major architecture change.
