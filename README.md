# II — исследование архитектуры искусственного интеллекта

Независимый исследовательский проект. Цель — исследовать компактную, обучаемую когнитивную архитектуру с явной памятью, проверяемыми навыками, выбором способа решения и минимизацией вычислений. Универсальный ИИ — исследовательская цель, не достигнутый результат. Ключевое требование — компактное представление знаний без потери требуемой корректности и скорости; масштаб образования до 100 млрд входных токенов исследуется поэтапно. Обязательные ориентиры сравнения: ChatGPT, Claude и DeepSeek ([протокол](docs/EVALUATION.md)).

## Основной приоритет — II v2 (решение владельца 2026-12-15)
[Архитектура II v2](docs/ARCHITECTURE-V2.md) · [Протокол оценки](docs/V2-EVALUATION.md) · [Задача #72](https://github.com/Designersss/ii/issues/72). v0.1 сохраняется как эталон C, не ограничивает новую архитектуру. Единый обучаемый цикл, выборочное вычисление, компактная память, проверяемые навыки, модель мира. Предварительные цели CPU 4 GiB, >=3x скорость и >=2x меньше RAM против сильного B при сопоставимом качестве/покрытии. V2-01 согласовано; V2-02 частично: [первый локальный пилот](prototype/v2/baseline/README.md), Qwen3-1.7B Q4_K_M, 4 paired HotpotQA validation questions, A 0/4, B BM25 1/4, median cold-process 3.025/11.346 s, native RSS 2214092/2261884 KiB. НЕ полноценный сильный эталон, сравнение II NOT RUN. По решению владельца V2-02 полноценное сравнение отложено до готовности собственного прототипа; V2-03 в работе; mass education NO-GO.

Историческая исследовательская сводка: R-09.4 — исследовательская оценка завершена: 8192/8192 синтетических статусов, 0% покрытия исходного языка FOLIO. R-10.1 — протокол и образовательный набор проверены. R-10.2 — малый синтетический пилот приобретения словаря пройден (312/312 новых комбинаций). R-10.3 — импорт 688 закреплённых структурированных троек и временные контроли пройдены. R-10.4 — локальное удержание, расширение словаря и полный снимок Store проверены; COGS dev raw coverage 0/3000. R-10.5 — проверка ёмкости 100000 synthetic triples/200000 evidence, 60000 query checks PASS; ворота массового образования не пройдены (NO-GO). COGS-pilot: supervised LF templates, dev/test/gen strict exact 2599/3000, 2603/3000, 8958/21000; структурное обобщение не достигнуто. COGS-composition: 63 new lexical bindings, nominal PP composition; dev/test/gen strict exact 2654/3000, 2659/3000, 15383/21000. Subject PP 756/1000, PP recursion 968/1000, CP recursion 0/1000. COGS-clauses: bounded CP composition, dev/test/gen exact 2683/3000, 2687/3000, 16227/21000; CP recursion 629/1000. Role guard reduces errors but over-refuses (15018/21000 exact, 22 wrong). Следующая работа R09/R10 — разрешение неоднозначности ролей, независимая оценка и интеграция. Общее понимание языка, интеграция, расширение ARC, внешние модели и незавершённые проверки R-06/R-07/R-08 остаются открытыми. Исторический архив остаётся локальным; общего универсального хранилища пока нет.

- [Дорожная карта](ROADMAP.md)
- [Правила работы](AGENTS.md)
- [Архитектурные решения](docs/ARCHITECTURE.md)
- [Реестр экспериментов](docs/EXPERIMENTS.md)
- [Цели и протокол оценки](docs/EVALUATION.md)
- [Внешние источники образования и научные бенчмарки](docs/PUBLIC-DATA-AND-BENCHMARKS.md)
- [Исследовательские задачи](https://github.com/Designersss/ii/issues)

Репозиторий является источником истины для дальнейшей разработки. Не путать исследовательские результаты с готовностью универсального ИИ. Не публиковать секреты, частные данные и закрытые обучающие материалы.

## Текущие задачи

- [#1 — Исторические эксперименты](https://github.com/Designersss/ii/issues/1): результаты и контрольные суммы зафиксированы; перенос исторических исходников и архивов отменён по решению владельца.
- [#2 — R-03.7: итоговая проверка масштабирования](https://github.com/Designersss/ii/issues/2): результаты в [R03-7](experiments/R03-7/README.md).
- [#3 — R-04: элементарные когнитивные операции](https://github.com/Designersss/ii/issues/3).

- [#14 — R-05: механизм мышления](https://github.com/Designersss/ii/issues/14).

- [#21 — R-06: самостоятельное обучение](https://github.com/Designersss/ii/issues/21).

- [#33 — R-07: достоверность и актуализация](https://github.com/Designersss/ii/issues/33).

- [#39 — R-08: метамышление](https://github.com/Designersss/ii/issues/39).

- [#44 — R-09: естественный язык](https://github.com/Designersss/ii/issues/44).

- [#49 — R-10: первичное образование интеллекта](https://github.com/Designersss/ii/issues/49).

Последующий COGS-roles: dev/test/gen exact 2781/3000, 2789/3000, 17458/21000; 58 gen errors, independent validation and integration remain open; mass NO-GO. [Отчёт](experiments/COGS-roles/README.md).

COGS-role-consistency (exploratory): repair gen 17505/21000 exact, 11 wrong, 3484 refused; independent validation pending. [Отчёт](experiments/COGS-role-consistency/README.md).

SLOG-transfer: zero-shot external test/gen repair exact 2699/4046, 4677/17000; 11/17 structural categories unsupported. [Отчёт](experiments/SLOG-transfer/README.md). Mass NO-GO.

SLOG-relative: strict test/gen exact 2947/4046, 7436/17000; center embedding 2000/2000 gen; COGS gen unchanged. [Отчёт](experiments/SLOG-relative/README.md). Mass NO-GO.

SLOG-questions: strict test/gen exact 3237/4046, 12187/17000; COGS gen unchanged. [Отчёт](experiments/SLOG-questions/README.md). Mass NO-GO.

SLOG-relative-gaps (experimental): strict test/gen exact 3451/4046, 13642/17000; new semantic errors require boundary resolution. COGS gen unchanged. [Отчёт](experiments/SLOG-relative-gaps/README.md). Mass NO-GO.

SLOG-boundaries (experimental): strict test/gen exact 3547/4046, 13890/17000; gen 90 wrong (85 case-only). COGS gen unchanged. [Отчёт](experiments/SLOG-boundaries/README.md). Mass NO-GO.

BABI-event-memory: external QA5 test adapted/direct 820/1000 exact; frozen raw 0/1000. Standalone event memory, native integration pending. [Отчёт](experiments/BABI-event-memory/README.md). Mass NO-GO.

BABI-native-memory: bounded native integration with existing entity/event/evidence components; 1000/1000 paired parity, 820/1000 QA5 exact. [Отчёт](experiments/BABI-native-memory/README.md). Mass NO-GO.

BABI-persistent-memory: bounded native event snapshot 200 scopes/850 events, 1000/1000 restart parity, revision controls PASS. [Отчёт](experiments/BABI-persistent-memory/README.md). Mass NO-GO.

BABI-multifact: bAbI QA2 test 1000/1000 answer and support exact; train-informed bounded grounding, native temporal replay, Python baseline parity. [Отчёт](experiments/BABI-multifact/README.md). Mass NO-GO.

## Приоритет с 2026-12-15 — II Prototype v0.1

Решение владельца: перейти от последовательной разработки элементарных учебных навыков к сборке целостного прототипа; использовать существующие открытые знания, синтаксические анализаторы и формальные алгоритмы как заменяемые инструменты, развивать собственное ядро памяти, обучения, мышления, метамышления, композиции навыков и проверки. Не строить оболочку LLM. COGS/SLOG/bAbI и исторические эксперименты остаются регрессиями, не отдельными целями оптимизации. Незакрытые R06–R10 не объявляются завершёнными.

| Этап | Результат |
|---|---|
| P01 | Первый запускаемый нативный CLI: импорт, snapshot, прямой поиск, классификационный вывод и проверяемые основания — ограниченная сборка PASS |
| P02 | Подключить готовый языковой компонент и grounding к CLI; измерить качество и полные ресурсы — следующий |
| P03 | Контролируемый импорт нескольких лицензированных открытых источников; компактность, provenance, обновление |
| P04 | Целостный пользовательский цикл и независимые реальные задачи, в том числе многофактные; отказы/ошибки/покрытие |
| P05 | Сопоставимое сравнение с ChatGPT, Claude, DeepSeek и сильными специализированными эталонами, при наличии разрешённого доступа |

[Задача #69](https://github.com/Designersss/ii/issues/69) — основной приоритет. [P01: исходники, запуск и результаты](prototype/v0.1/README.md). 840/840 регрессионных запросов (688 прямых, 52 выводимых, 100 unknown), 12 controls, UBSan PASS. Полная интеграция и естественный язык не достигнуты. Массовое образование и публичная публикация только после измеримых ворот, прежнее NO-GO сохраняется.

P02 (first integration): [report](prototype/v0.1/language/README.md), ready spaCy 3.8.21/en_core_web_sm 3.8.0, 421/452 Wikidata labels, native IPC. Known-projection generated 368/648 exact, 280 refused, 0 wrong; 6 unsupported controls correct; 92 of 740 underlying relations excluded for missing/nonunique labels. Warm pipeline p50/p95/p99 2.36/3.63/4.20 ms including refusals; Python RSS 160688 KiB, venv 242 MiB, total RSS not measured. Partial P02, no independent natural QA or baseline comparison; P03 bounded knowledge expansion and representative end-to-end evaluation next. Mass NO-GO.

V2-03 first native cycle: [report](prototype/v2/core/README.md), #72. C++20 shared task/budget and verification, direct retrieval, forward/backward graph inference, bounded arithmetic; no pretrained LLM/Python runtime. 1143/1143 regression statuses/values, 18 controls and UBSan PASS. Fixed/adaptive logical units 6244/5687 (-8.92%); variable batch timing, no robust speed claim. 136832 B binary, 39016 B snapshot, 4336 KiB native smoke RSS. Static degree heuristic, not learned; next learned routing and independent evaluation. V2-02 strong B deferred until own prototype comparison, not completed. Mass NO-GO.

V2-03 learned routing: [report](prototype/v2/routing/README.md), #72. Rust 1.100.1 optional native C ABI with C++20 shared solver; 4603 training traces, 4800 held-out synthetic graph queries (960 unseen family), 44 cells/885 B model. All full-budget statuses match; tight degree/learned 3658/3648 of 4800, full logical units 236812/236916, no learned advantage. Real projection CLI 841/841, original core 1143/1143, Rust 2 tests, C++ UBSan PASS. Hybrid unstripped binary 5494672 B, smoke RSS 4764 KiB vs standalone 4300 KiB. Retain simple default, hybrid optional; V2-04 own learned semantic representation next. Strong B and full independent evaluation open, mass NO-GO.

V2-04–06 integrated pilot: [report](prototype/v2/integrated/README.md), #72. Native C++20 text-to-task classifier (74 demos, 295 features), three synthesized/versioned skills, learned world transitions (128 observations) and bounded planning. Final regression 346/369 (23 refusals), fresh generated 268/286 (18 refusals), no wrong there; 120/120 held-out synthetic map statuses/plans, 18+9 controls, UBSan PASS. Binary 235320 B, native smoke RSS 5120 KiB, model+dictionary 51930 B incl inactive revision. Entire raw SVAMP 0/1000 and GSM8K-test 0/1319, all refused. V2-04–06 first bounded integration only; raw natural-language gate failed, V2-07 other-model comparison NOT RUN. Next executable semantic learning from suitable real supervision, broader composition and independent coverage. Mass NO-GO.

V2-04 executable-program pilot: [report](prototype/v2/programs/README.md), #72. 9574 native train examples from GSM8K/MathQA, dev 73/1442 best unfiltered; gate failed. Raw research candidates GSM8K 48/1319 and SVAMP 31/1000, 2090 wrong and 150 refusals; zero promoted. All model digests reproduced, 2319 integrated parity, 18+5 controls, integrated UBSan smoke PASS. Contextual semantic learning remains blocker; other-model comparison NOT RUN, mass NO-GO.

V2-04 contextual program research: [report](prototype/v2/contextual/README.md), #72. Own 397473-param contextual tree model trained on 9608 examples, 8 CPU epochs. Dev 28/1442 vs prior lexical 73; hybrid .25 79/1442, oracle top32 289/1442. New MathQA test hash sample 512, 313 numeric scoreable: lexical/context/hybrid 113/82/115, oracle 131; not official MC metric. 8771 independent RPN replays, controls PASS; gate failed, no promotion or native port, no external-model comparison. Lab smoke RSS 352976 KiB. Next improve quantity/event/goal grounding and candidate coverage; mass NO-GO.

V2-04 quantity graph/inventory: [report](prototype/v2/quantities/README.md), #72. 9608 train programs, 33206 quantity/48790 pair supervision; graph top128 oracle 578/1442, 52 exact; lexical+graph 88/1442 vs 73 baseline. Inventory + lexical+graph 91/1442; two fresh disjoint MathQA-dev samples, numeric scoreable 291 and 324: baseline vs graph rerank 101/102, baseline vs enriched 111/108. Gold pair signature ambiguous in 508/570 covered cases. 27778 independent RPN replay entries, 6 controls, both model files retrained byte-identical. Gate FAIL, no promotion or native port, no other-model comparison. Move to explicitly supervised cross-domain semantic grounding rather than further tuning reused math dev. Mass NO-GO.

V2-04 learned semantic roles + local evidence: [report](prototype/v2/semantics/README.md), #72. UP English-EWT raw syntax via existing spaCy, own native-trained heads, 176815 predicate/407343 role examples. Held-out 2058 valid sentences: head-role F1 .486433→.682391, joint sense-role .434620→.599626; sense-frame F1 .754777→.742410. High precision .929041 at recall .075381. Local C++ hypothesis bridge 2058/2058 parity, 7198 edges, 780 joins, 15956 evidence checks, 12+5 controls, UBSan PASS. Both weight files retrained byte-identical; no full source reprepare. Native bridge isolated, no global promotion/default runtime change; actual semantic correctness limited, cross-sentence binding open. Other-model comparisons NOT RUN, mass NO-GO.

V2-04 cross-sentence binding: [report](prototype/v2/discourse/README.md), #72. bAbI QA11/QA13 official test, train-informed bounded movement adapter, #80 frozen parser/roles. No-link 0/2000, syntax+native memory 1392/2000, role-gated 446/2000; exact supports for every correct answer, zero wrong, rest refused. Native verifies antecedent group/source IDs and current state, 6000 native/Python parity, 9 controls, UBSan and full run.sh reproduction PASS. No learned gate advantage; synthetic domain only, no default runtime/global promotion. Next independent non-templated document-level QA/grounding; V2-07 NOT RUN, mass NO-GO.

V2-04 real document QA diagnostic: [report](prototype/v2/docqa/README.md), #72. HotpotQA distractor 200 train/100 validation fixed rows, simple vs learned retrieval with same answer head: both docs 36→52, support macro F1 48.49→54.85%, answer EM 9→13, joint EM 1→2. Learned comparison subset retrieval regresses (14→2/22 both docs); gold-support oracle only 18/100 exact. 200 source/score checks, weights/predictions reproduced byte-identically from fixed features; full feature regeneration not repeated. No promotion or native port, V2-07 external comparison NOT RUN, mass NO-GO. Next question-conditioned semantic relation/answer grounding and comparison reasoning.

V2-04 question-conditioned reasoning pilot: [report](prototype/v2/reasonqa/README.md), #72. Frozen 200 train/100 reused dev/100 fresh HotpotQA validation (1200–1299). Both docs 55→65, comparison subset 10→21/23, support macro F1 52.04→55.57%, answer EM unchanged 10/100, joint 1→2. Date hypothesis dev 1/2 exact, heldout no applicable cases. 12 controls, 1800 repeated-config metric checks, weights/metrics/operations byte-identical replay from fixed features; no full feature regeneration. No promotion or native port, no external model comparison. Next explicit question decomposition and intermediate relation grounding supervision, not more ad hoc retrieval features. Mass NO-GO.

V2-04 learned decomposition skeletons: [report](prototype/v2/decomposition/README.md), #72. BREAK QDMR-high-level 15784 fit/1719 calibration/3130 official dev. Majority/centroid/learned exact operator+dependency skeleton 833/1270/2025; margin1 frozen selective 1460/1840 accepted, 1290 refusals, 380 wrong. One normalized train/dev overlap excluded diagnostic 2024/3129 unfiltered. 20230 native/Python plan schedules, 48881 nodes, 10+5 controls, UBSan, full source-to-evaluation reproduction PASS. No literal operands, operation execution, answer or full QDMR metric, no default runtime promotion. Next ground intermediate arguments/relations and execute checked steps. V2-07 external comparisons NOT RUN, mass NO-GO.

V2-04 content anchors + typed execution: [report](prototype/v2/grounded-plan/README.md), #72. BREAK 15705 fit valid/339966 token-node rows, reused 3130 dev: gold-skeleton anchor F1 .729480 vs all words .516899; predicted skeleton .684150, joint exact content sets+skeleton 201/3130. Typed executor separately 688 direct-pair +52 derived-pair real projection plans, 1000 synthetic computation,100 correct unknown refusals; 1534 witness checks,11 controls, UBSan, full feature/model/evaluation replay PASS. No automatic anchor-to-operand translation or raw QA execution. No default runtime change or external comparison; next role-specific operand binding and fresh end-to-end QA. Mass NO-GO.

V2-04 raw financial document -> checked arithmetic: [report](prototype/v2/finqa/README.md), #72. FinQA 5670 fit/581 cal/883 official dev, 73916 operand rows, own 1 MiB weights. Raw pipeline one binary op, custom answer metric: 86 correct/441 candidates/883 total, 355 wrong, 442 refused, 82 exact programs. Gate FAIL; 437/475 supported gold operand pairs available, 282/441 identical selected values. 1407 native executions, 1424 independent source checks, 8 controls, full preparation/fit/eval parity and UBSan dev replay PASS. No official scorer, general BREAK binding, baseline comparison or production promotion. Next joint operand binding with relation/unit constraints, fresh evaluation. V2-07 NOT RUN, mass NO-GO.

V2-04 joint financial operand binding: [report](prototype/v2/joint-finqa/README.md), #72. 2702 fit questions,46649 pair rows; calibration selects weight2 (88 vs36 correct), gate FAIL. Fresh FinQA official test 1147: independent→joint 94→186 correct, 85→180 exact ordered programs, 375→6 equal operand values, both 551 candidates. Nonoverlap 93→184/1139; 106 paired gains,14 losses. 4914 independent source/arithmetic checks,4826 native executions, full feature/fit/calibration reproduction and UBSan test parity PASS. Custom score, no official scorer or external comparison. No default promotion. Next multi-step references and typed unit/period grounding on fresh data. Mass NO-GO.

V2-04 register programs and exact rationals: [report](prototype/v2/multistep/README.md), #72. Literature ELASTIC/DyRRen/PAL/PoT/APOLLO/FINDER/PathSymphony; compact learned typed program + step-conditioned binding + bounded search preferred, no universal best proven. 38 skeletons, 121363 binding rows. Reused FinQA calibration previous/greedy/beam 88/99/166 correct of581; fresh TAT-QA dev numeric subset 76/98/133 of718, beam 547 numeric candidates vs267 previous, precision falls 28.46→24.31%, nonnumeric not scored; no official evaluator. Native rational registers, 4228 selected program trace checks,2000 seeded scenarios,11 controls,UBSan parity, both weights refit byte-identical; full feature/eval rerun not done. No dynamic intermediate retrieval/semantic unit verification/default promotion, no external model comparison. Next step-conditioned evidence and adaptive verification/search with fresh evaluation. Mass NO-GO.
