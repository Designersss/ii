# V2-02 baseline pilot — 2026-12-15

## Setup and evidence
CPU VPS AMD EPYC-Rome x86_64, nproc=2 (3 logical CPUs listed by lscpu, 2 used), AVX2, 7934 MiB RAM. Model [ggml-org/Qwen3-1.7B-GGUF](https://huggingface.co/ggml-org/Qwen3-1.7B-GGUF) Q4_K_M, Apache-2.0, revision daeb8e2d528a760970442092f6bf1e55c3b659eb, file Qwen3-1.7B-Q4_K_M.gguf, 1282439264 bytes, SHA256 d2387ca2dbfee2ffabce7120d3770dadca0b293052bc2f0e138fdc940d9bc7b5. Not claimed newest/best model in 4 GiB. llama.cpp [b13335](https://github.com/ggml-org/llama.cpp/releases/tag/b13335), version 1.1.1-dev commit c873d177e GNU 11.4.0, CPU archive llama-b13335-bin-ubuntu-x64.tar.gz SHA256 68014731fa55d175a907b4ece891da0523ac4cc6e323e90bd3d442076c5d2a1c. Python 3.14.4. Native CPU haswell backend selected. No weights/binaries/data committed.

HotpotQA distractor validation [dataset](https://huggingface.co/datasets/hotpotqa/hotpot_qa), CC BY-SA 4.0. API rows offset=0 length=8 frozen before viewing answers; raw response SHA256 3bf7ed9ae815a1929e46bb4d9d58e09412f39b308ecd645c5cb11e7ce3c739ee. Completed only indices 0..3 (first four consecutive, not selection by score); remaining 4..7 NOT RUN. Small diagnostic, not official full split or statistically representative. Public pretraining contamination unknown.

## Reproduction
Obtain the exact model and runtime artifacts above from their pinned URLs; verify hashes. Use Python tarfile extractall(filter="data") in private workspace (GNU tar failed with Function not implemented; standard Python extraction worked). Get the exact dataset response with:
```sh
curl -fL -o hotpot8.json 'https://datasets-server.huggingface.co/rows?dataset=hotpotqa%2Fhotpot_qa&config=distractor&split=validation&offset=0&length=8'
```
If response hash changes, do not silently substitute; preserve original frozen input locally or mark a new sample. From a private workspace run the following for each index 0..3:
```sh
python3 /path/to/ii/prototype/v2/baseline/cli_pilot.py /path/to/llama-completion /path/to/model.gguf /path/to/hotpot8.json 0
```
Seed 42, temperature 0, ctx 2048, 2 generation and batch threads, no GPU, max 24 tokens, manually specified ChatML non-thinking template with empty think block, concise answer prompt. New model process per request, OS cache not flushed. A: question only. B: lexical BM25 top3 of 10 supplied paragraphs (title+sentences, no gold passed to retrieval or model). Answer scoring after inference: official-style normalized EM/token F1 (not official full scorer invocation), document-level supporting-title recall. No sentence citations generated, no independent proof verification. B is a preliminary retrieval-augmented reference, NOT validated strong hybrid baseline with tools/long-term memory. Same model/prompt format both modes; context and instruction differ intentionally. No independent full-system v0.1/v2 comparison yet.

## Raw results and interpretation
See results.jsonl, 8 actual requests. A: 0/4 EM, mean F1 0, 2 wrong/2 noanswer, median 3.024988 s, peak native process RSS 2214092 KiB. B: 1/4 EM, mean F1 0.25, 1 wrong/2 noanswer, median 11.346052 s, peak native RSS 2261884 KiB. B retrieved 5/8 gold title occurrences; both titles on 2/4 questions. Median prompt evaluation A 1203.135 ms, B 9218.155 ms. Wall times include process startup, prefill, generation and B retrieval; exclude one-time model/data verification and outer Python startup. Not warm resident latency, total concurrent process memory, or quality-matched speed comparison. One arithmetic smoke query "What is 2 + 3?" -> 5, native RSS 2211576 KiB, elapsed 3.25s. No resource advantage of II inferred.
Server-based pilot.py (shared retrieval/metrics functions used by CLI) initialized model in 1.626s and reported loopback listening; request did not complete before 45s executor limit; no HTTP results, no production service. CLI successful. Initial API fetch timeouts resolved with curl. No request server persists as part of this design. Server path unvalidated. Full A/B validation, resident-mode timings, stronger model/retriever/tool configurations, total RSS, repeated trials and independent evaluation remain open. No paid calls. Model/archive/8-row input retained only in laboratory VPS workspace ii-v2-baseline-20261215.

## Decision
V2-01 design agreed; V2-02 partial. First execution and real QA diagnostic PASS as execution, not quality gate. Improve strong baseline before declaring architecture advantage; use a larger fixed independent sample and retrieval/tool variants, compare C and D on the same input. Mass NO-GO.
