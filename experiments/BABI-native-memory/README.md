# BABI-native-memory (R09/R10)

## Hypothesis and implementation
Replace the previous Python event-memory executor with a C++20 bridge reusing actual unchanged R04.1 entities, R04.4 events and R07.1 temporal evidence components. The Python language adapter from BABI-event-memory remains unchanged. Export parsed transfer frames and query patterns, explicit story scope and source line; unsupported questions represented by an invalid query so full denominators remain. Native entities share identifiers within each story; events store agent/theme/recipient participants; evidence associates each event with its original story/line locator, observation time and withdrawal state. Select latest compatible past event, separately forward-scan participants and temporal evidence to verify the result and source. No source truth guarantee: verification is internal to the parsed memory. Withdrawal controls and historical queries are synthetic controls, not features of QA5. Reset between stories. This is a bounded integration of existing native modules, not the complete numeric R03.6.4 core, R07.3 reasoning DAG, durable memory or a public API.

## Protocol
[Previous bAbI QA5 study](../BABI-event-memory/README.md), same archive SHA256 84f5296ab9a1ad0dc9464e08c491d65cd08830fca3acae9ab86f75e0fb81573c (CC BY 3.0, Facebook Inc.), pinned COGS 165a7b669eade971fa47bf568a2e51925360fed8. No corpus redistributed. Frozen sources and input archive checked; fit same COGS train and bAbI train vocabulary only. Re-evaluate known QA5 test solely to compare native execution against the actual Python reference on identical adapted inputs. Test answers/support labels excluded from prediction; separate scorer. Twelve native controls: temporal boundaries, latest proof, stale and incorrect proof rejection, unknown and malformed query, wildcard, withdrawal, historical asof and story isolation. GCC C++20 -O2 -Wall -Wextra -Werror and UBSan build; identical native/UBSan outputs. Python adapter py_compile PASS. Deterministic, no seed.

## Results
| Metric | Result |
|---|---:|
| Parsed transfer events |850|
| Queries |1000|
| Native/Python paired identical |1000/1000|
| Exact / wrong / refused |820 / 2 / 178|
| Internal evidence checks |822/822|
| Official support ID matches |820/822 answered|
| Native controls |12/12 PASS|
| UBSan |PASS|

The same two wrong answers retain internally consistent but gold-mismatching sources. No accuracy improvement or independent external validation claimed. The adapted parser still fails to cover many natural-language statements; evidence checking cannot fix parser or retrieval semantic errors.

## Resources
VPS GCC 15.2.0, Python 3.14.4; hardware not newly measured. Native query+internal verification p50/p95/p99 1030/2340/3130 ns, one warm batch of 1000 queries including refusals. Native process peak RSS 4060 KiB, binary 109648 B; serialized parser/adapter state 468823 B; temporary frame stream 40751 B. These are separate measurements, not total working memory or compression claims. Python export including reference execution and serialization: 0.46 s elapsed, 34016 KiB RSS; fit RSS 50184 KiB. Native elapsed rounded to 0.00 s by GNU time; no meaningful end-to-end per-request latency, concurrency, cold starts, persistent storage, energy or strong external baseline measurements. The two processes run sequentially; do not sum latency percentiles or compare native microseconds against LLM response times.

## Reproduction
From repo root: bash experiments/BABI-native-memory/run.sh /path/to/COGS /path/to/babi.tar.gz. Requires pinned COGS Git repo, archive, Python 3, GNU time, GCC C++20 and UBSan. Frozen dependency hashes, raw logs and dataset hashes recorded. Temporary models/frames/results removed after run.

## Decision
GO for bounded native integration research. Next: improve language coverage and query semantics, persistent snapshot with provenance and revision checks, then independently evaluate multi-fact reasoning and measure whole pipeline. Existing full-core integration, independent raw language/role-shift gates, LLM and stronger benchmarks remain open. No new roadmap number or substantial architecture change. Mass education NO-GO.
