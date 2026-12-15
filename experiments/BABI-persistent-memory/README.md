# BABI-persistent-memory (R09/R10)

## Hypothesis and implementation
Preserve the bounded native event/evidence memory from BABI-native-memory across separate processes, including scope, original source line, event participants, and withdrawal time. Reuse unchanged R04.1/R04.4/R07.1 via the preceding native bridge (extract its declarations before main at build time; original source unchanged). Versioned canonical II-EVENT-1 snapshot stores scope and event records; reconstruct entity IDs, event schema, source locators, evidence records and indexes deterministically on load. The constrained schema derives source locator from scope:line, and begin/known from line, end infinity and positive sign; unsupported evidence is rejected during encoding, not silently dropped. This is a snapshot of the bounded transfer-event model, not the entire native core or arbitrary provenance. Store all 200 story scopes, not just the current story. Read-only historical queries avoid future lines even when later facts are already loaded. Withdrawal and new event revision tested separately.

## Integrity and limitations
Bounds: 16 MiB payload, 100000 records, 10000 scopes, printable ASCII tokens up to 128 characters; FNV-1a 64-bit checksum detects accidental corruption, not malicious tampering. Canonical encoding is required after decoding. Invalid snapshot builds only a temporary candidate store; live original unchanged in controls. Staged file plus same-directory rename in single-writer private test directory; no fsync, power-loss guarantees, concurrent writers, transactional log, or durable public service. Not a security boundary. Initial build exposed nested main macro collision; fixed by build-time declaration extraction before freeze. Fourteen snapshot controls including seven malformed inputs and six separate-process revision controls PASS. No general persistence of language adaptation history, arbitrary evidence types, or numerical/reasoning subsystems.

## Protocol
[Previous native experiment](../BABI-native-memory/README.md), same pinned COGS train and bAbI v1.2 QA5 archive SHA256 84f5296ab9a1ad0dc9464e08c491d65cd08830fca3acae9ab86f75e0fb81573c (CC BY 3.0, Facebook Inc.), frozen dependencies verified. Refit unchanged train-only adapter to regenerate the frame stream for this new restart test. Raw test labels and support IDs used only by separate scorer. Write process answers online then saves all events; fresh read process loads snapshot and answers historical queries without rebuilding events from incoming fact rows. Compare all answers/source IDs to online output and actual Python reference. Separate seed/revise/inspect processes verify withdrawal, historical states, additional fact, stale proof rejection and scope isolation. Canonical rewrite cmp and UBSan output cmp PASS. Deterministic, no seed. Known test regression, not independent generalization or improvement claim.

## Results
| Metric | Result |
|---|---:|
| Scopes / parsed events |200 / 850|
| Queries |1000|
| Online/restart/Python parity |1000/1000|
| QA5 exact / wrong / refused |820 / 2 / 178|
| Internal evidence checks per run |822|
| Gold support matches |820|
| Snapshot controls |14/14 PASS|
| Separate-process revision controls |6/6 PASS|
| Canonical rewrite / UBSan |PASS|

The same two wrong answers and 178 refusals persist; retention is not accuracy improvement. Snapshot SHA256 2e4f6128623a0d98091bf0e3d103132f191704be9b136d192fdefcf74ca9d7ca. No data redistributed.

## Resources
VPS GCC 15.2.0, Python 3.14.4; hardware not newly measured. Canonical event snapshot 29091 B, separate learned parser/adapter 468823 B, experimental executable 137680 B. Native write/read peak RSS 4952/4964 KiB, GNU time rounded both elapsed to 0.00 s; no meaningful latency estimate. Snapshot represents full logical bounded event model, not general knowledge, source text, full runtime or compression comparison. Additional parser code, Python process, external sources and unrelated subsystems not included in native RSS. No full-scale, concurrent, crash or cold-latency evaluation.

## Reproduction
From repo root: bash experiments/BABI-persistent-memory/run.sh /path/to/COGS /path/to/babi.tar.gz. Requires pinned COGS repository, archive, Python 3, GNU time and GCC C++20 with UBSan. All snapshots and frames temporary; raw aggregate log results.txt. Compare counts and canonical output, not absolute times.

## Decision
GO for bounded persistent event memory and multi-fact reasoning research. Next: connect actual reasoning across facts to this memory, independently evaluate multi-hop questions and provenance, and only then optimize and expand. General durable memory, full core integration, independent raw language/role-shift validation, source truth checking and strong baselines remain open. No new roadmap number or substantial architecture change. Mass education NO-GO.
