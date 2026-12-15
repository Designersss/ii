# P02 — off-the-shelf language adapter (first integration)

Use spaCy 3.8.21 with en_core_web_sm 3.8.0 (MIT model, https://spacy.io/models/en/#en_core_web_sm) for dependency parsing and lemmas, not a new manually built parser or LLM. A bounded schema adapter resolves subject and complement spans to unique exact English Wikidata labels; supports affirmative is/are questions with instance of (P31), subclass of (P279), and simple copula interpreted explicitly as P31. Reject unsupported forms, negation, conjunction and ambiguous/missing labels. This limited grounding is hand-designed and does not generalize to arbitrary natural language. Native P01 executor unchanged; one persistent subprocess per session. Print supported/unknown/conflict/etc status, grounded relation and native proof IDs/source locators. Unknown does not mean false.

Labels: Wikimedia Wikidata wbgetentities API, English labels requested for 452 IDs from the previously pinned 688-triple projection, retrieved 421 labels 2026-12-15. CC0 structured data, https://www.wikidata.org/wiki/Wikidata:Data_access. Frozen labels.json (13451 B) and retrieval script; live labels may change or differ from the historical fact projection. Exact label uniqueness only within this snapshot, not global entity disambiguation. 31 IDs missing English label. No live query of facts or answer generation.

## Test
Freeze code/model/labels before generated regression. On known projection, generate explicit instance/subclass questions for every direct or reachable derived triple with both unique labels. 608 direct (360 exact, 248 refused), 40 derived (8 exact, 32 refused), 6 unsupported controls correctly refused. 368/648 = 56.79% answered and grounded correctly; 280 refused, 0 wrong in this positive-only generated set. Six controls are not a representative negative benchmark. Total underlying 740 supported relations, 92 excluded from generated denominator because labels missing or nonunique. Across full underlying set, coverage 368/740 = 49.73%; do not present 100% accuracy among accepted as general accuracy. No independently authored or held-out natural questions, negative grounding benchmark or baseline comparison. Refusals not all diagnosed. Example successful probe after scoring: "Is Palace Bridge an instance of metal bridge?" supported/direct, Q148970 P31 Q3397572, source projection bridges.tsv. Potsdam city question in raw log refused; cannot answer arbitrary fact questions. Initial installation of 3.8.14 unavailable for platform; installed 3.8.21. Initial test invoked system Python because realpath resolved venv symlink; corrected before measured run. No parser tuning based on evaluation.

## Resources
VPS Python 3.14.4, GCC 15.2.0, hardware not remeasured. Model initialization 349379129 ns; warm parse + grounding + native IPC + lookup/proof p50/p95/p99 2361855/3626488/4202870 ns (all 654 generated/control inputs, includes refusals, excludes interactive rendering and cold startup). Python process peak RSS 160688 KiB, elapsed 2.75 s for full evaluation including import/model load, oracle/generation and IPC; native child peak not separately measured, not total simultaneous RSS. Dedicated venv 242 MiB disk via du -sh (includes interpreter links/dependencies, no model-only measurement); label JSON 13451 B, snapshot 39016 B, native binary 126248 B. This is a material resource cost of the external analyzer and not evidence of superior speed or compactness versus LLMs. No comparison to direct exact lexical matching, other parsers or LLMs.

## Reproduce / use
From repo root, create a Python 3.14 venv with pinned dependencies:
```sh
python3 -m venv /tmp/ii-lang
/tmp/ii-lang/bin/python -m pip install -r prototype/v0.1/language/requirements-lock.txt
bash prototype/v0.1/language/run.sh /tmp/ii-lang/bin/python
bash prototype/v0.1/build.sh /tmp/ii-v01
/tmp/ii-v01 import experiments/R06-6d/projection.tsv /tmp/ii-v01.snapshot
/tmp/ii-lang/bin/python prototype/v0.1/language/chat.py /tmp/ii-v01 /tmp/ii-v01.snapshot prototype/v0.1/language/labels.json
```
Type the successful example above, or exit. Run.sh validates frozen hashes; supplied absolute venv interpreter path required. Dependencies version-pinned; not all wheels hash-pinned. No fresh-environment lock reinstall check. Raw aggregate output in results.txt. No deployment/public service.

## Decision
P02 first integration PASS, coverage insufficient for closure. Do not spend another long series on toy grammar. Next prioritize controlled real-knowledge expansion P03 and a representative independent end-to-end question set, use diagnostics to choose grounding/representation improvements and evaluate the cost of the language component. Preserve refusal behavior; no mass education or superiority claim. Full core integration and general language remain open.
