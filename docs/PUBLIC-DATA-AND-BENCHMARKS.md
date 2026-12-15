# Внешние данные и научные бенчмарки II

Решение владельца 2026-12-14: расширить источники образования и оценивать II на принятых в исследованиях ИИ задачах, изучая опубликованные методики и результаты. Не ограничиваться Wikidata и самодельными тестами. Это уточнение исследовательской программы, не утверждение о готовности II к языковым бенчмаркам.

## Образовательные источники (кандидаты, не загруженный корпус)
| Источник | Материал | Применение |
|---|---|---|
| [Wikidata](https://www.wikidata.org/wiki/Wikidata:Database_download) | Структурированные утверждения | R06.6/R07: факты, provenance, время |
| [DBpedia](https://www.dbpedia.org/resources/) | Энциклопедические отношения и данные | Альтернативный граф для R07 |
| [ConceptNet](https://github.com/commonsense/conceptnet5/blob/master/DATA-CREDITS.md) | Общеизвестные отношения понятий | R07/R09; CC BY-SA 4.0, учитывать условия распространения |
| [Open English WordNet](https://github.com/globalwordnet/english-wordnet) | Лексические понятия и связи | R09, небольшой структурированный импорт после проверки лицензии версии |
| [FineWeb-Edu](https://huggingface.co/datasets/HuggingFaceFW/fineweb-edu) | Образовательный веб-текст, sample-10BT, streaming | R09/R10, потоковые ограниченные выборки |
| [FineWeb](https://huggingface.co/datasets/HuggingFaceFW/fineweb) | Веб-корпус, готовые выборки | R10 |
| [Dolma](https://docs.allenai.org/training_data/dolma/index.html), [первый релиз](https://allenai.org/blog/dolma-3-trillion-tokens-open-llm-corpus-9a0ff4b8da64) | Разнообразный корпус, исходный релиз 3 трлн токенов | R10; версии и лицензии различаются |
| [OpenStax](https://openstax.org/) | Учебники | R09/R10; проверить условия конкретного издания |

Перед импортом: закрепить версию, источник, лицензию и разрешения исходных материалов, хэши, объём, язык, качество, фильтры, дубликаты, время и область применимости. Проверить права на перераспространение производных данных, не считать открытый доступ разрешением на всё. Не импортировать личные/секретные материалы. Не загружать полный корпус без пилота. Разные источники должны иметь общий семантический интерфейс, а не зависимость архитектуры от формата конкретного сайта. Начинать с доступного небольшого источника; при недоступности переходить к другому с явно обозначенной заменой, не подменять реальные данные синтетическими. Исходная проверка R06.6-native-full по пяти закреплённым файлам остаётся открытой; дополнительный источник не засчитывать как её прохождение. Не менять сетевую политику и не использовать рабочий VPS для экспериментов без согласования.

## Внешние бенчмарки по способностям
| Бенчмарк и публикация | Что измерять | Этап |
|---|---|---|
| [RuleTaker](https://github.com/allenai/ruletaker), [ProofWriter, ACL 2021](https://aclanthology.org/2021.findings-acl.317/) | Дедукция, true/false/unknown (OWA), глубина вывода, валидность доказательств, отказы | R07: структурированная проекция; R09: исходный текст |
| [FEVER](https://fever.ai/), [код и статья](https://github.com/awslabs/fever) | Supported/refuted/not enough info, label accuracy, FEVER score с необходимыми свидетельствами | R07: данное свидетельство при доступности структурирования; R09: полноценный поиск/текст |
| [bAbI](https://github.com/facebookarchive/bAbI-tasks) | Простые цепочки событий, память, причинно-логические задачи, точность по задачам | R07–R09; текстовый тест только после языкового интерфейса |
| [ARC-AGI-2](https://github.com/arcprize/ARC-AGI-2) | Приобретение абстрактных правил из примеров, точное совпадение выходной сетки | R08: отдельный адаптер после реализации представления сеток; публичная оценка и закрытая оценка различаются |
| [SimpleQA / simple-evals](https://github.com/openai/simple-evals), [SimpleQA Verified](https://deepmind.google/research/evals/) | Краткие фактологические ответы; correct/incorrect/not attempted по официальному скореру, риск галлюцинаций | R09/R10 |
| [MMLU-Pro](https://github.com/TIGER-AI-Lab/MMLU-Pro) | Широта знаний и решение задач, accuracy по предметам | R10 |
| [LiveBench, ICLR 2025](https://proceedings.iclr.cc/paper_files/paper/2025/hash/e4a46394ba5378b3f9a186a5b4c650d1-Abstract-Conference.html), [результаты](https://livebench.github.io/) | Математика, рассуждение, код, язык, работа с данными, инструкции; официальный скорер и версия | R09/R10 |
| [KILT](https://github.com/facebookresearch/KILT) | Знания, retrieval и provenance | R09/R10 |

Общие инструменты и методики: [Stanford HELM](https://crfm-helm.readthedocs.io/en/latest/) — многомерная воспроизводимая оценка; [OpenAI simple-evals](https://github.com/openai/simple-evals) — референсные реализации, не актуальный полный лидерборд; [Artificial Analysis](https://artificialanalysis.ai/methodology/) — независимые измерения качества, задержки, токенов и цены; [MLPerf Inference](https://mlcommons.org/benchmarks/inference-datacenter/) — методики нагрузки, качества и производительности. Не утверждать официальный MLPerf результат без соблюдения полного протокола.

Исторический пример опубликованных сравнений: [карта DeepSeek-V3](https://huggingface.co/deepseek-ai/DeepSeek-V3?library=transformers), декабрь 2024, конкретные GPT-4o 0513, Claude-3.5-Sonnet-1022, DeepSeek-V3. MMLU (EM) 87.2/88.3/88.5; GPQA-Diamond pass@1 49.9/65.0/59.1; AIME 2024 pass@1 9.3/16.0/39.2 (проценты, соответственно). Это самоотчёт производителя на исторических версиях, не прямое испытание II и не текущие лидеры. При фактическом запуске сверить современные доступные модели и точные протоколы; сохранить дату, ID, режим, настройки, источник результатов.

## Единое правило сравнения
1. Сначала выбрать задачу, официальный split и скорер, зафиксировать входы, режимы, лимиты, версии, лицензии и критерии до оценки. Обучающие данные не должны включать тестовые ответы; публичные бенчмарки могут быть известны моделям, дополнить свежим holdout. Не менять тесты после результата, не объявлять публичный тест слепым.
2. Различать три режима: A — формальный/структурированный тест механизма, B — исходный вход бенчмарка end-to-end без инструментов, C — одинаково доступные инструменты/поиск с одинаковым бюджетом. Не сравнивать A напрямую с B/C. Ручная формализация и отбор поддерживаемых примеров — привилегированный вход, отражать покрытие, стоимость и исключения, публиковать трансформацию без утечки ответа.
3. Официальная метрика каждой задачи плюс correct/all, покрытие, ошибки, отказы, недопустимые ответы, доверительные интервалы где применимы. Нельзя считать обоснованный unknown неправильным отказом при совпадении с меткой unknown. Для доказательств — валидность, актуальность и ссылка на факты; для factual QA — точность утверждений и источников, не просто число цитат.
4. Скорость: полное время до корректного ответа, p50/p95/p99, throughput при фиксированном качестве/нагрузке, холодный/тёплый режим, время первого токена и скорость вывода если применимо. Раздельно обучение, индексирование, извлечение, reasoning, проверка и форматирование; внутренние наносекунды не сравнивать с облачными секундами.
5. Ресурсы: полный размер рабочего состояния, код, обязательные индексы/источники, пиковая RAM/VRAM, CPU/GPU, энергия только если измерена, цена фактических вызовов. Предобучение/постоянное обновление и in-context learning различать. Не оценивать закрытые ресурсы по догадкам. Сравнение при равном качестве/покрытии или равном бюджете.
6. Три группы ориентиров: предыдущий II, простой сильный специализированный алгоритм, ChatGPT/Claude/DeepSeek. Отдельно published reference, reproduced baseline, direct run; NOT RUN при недоступности и без платного API до согласования бюджета. Не сравнивать проценты разных тестов и разных версий. Внешние результаты должны содержать ссылку, дату и оговорки; не заимствовать вывод о лидерстве из чужого лидерборда.

## Проверка доступности и ближайшая работа
2026-12-14: через GitHub получен список ARC-AGI-2 (commit f3283f727488ad98fe575ea6a5ac981e4a188e49, 1000 training, 120 public evaluation JSON), реально прочитан training/data файл data/training/00576224.json (blob decb19e8c4fd902945bf3b3a1d432fac79f4c30e, 2 train examples, 1 test example); содержимое публичных evaluation файлов не читали. У Open English WordNet доступен список YAML в commit 31eff7383c1e4e23e795047ee6ffa5299cc21155; содержимое и лицензию ещё не проверяли. У репозиториев RuleTaker/NLProofS в деревьях не найдены прямые meta-test.jsonl; потребуется получить официальный архив или проверенную копию через другой доступный источник и сверить версию/лицензию. Доступность списка/одного примера не означает загрузку всего корпуса в локальную среду.

R07.1: сначала формальная модель свидетельства. В R07.2–4 подключить ProofWriter OWA и FEVER как внешние ориентиры; испытать доступные структурированные примеры с заранее определённой трансформацией, зафиксировать оригинальный скорер и покрытие. Если официальный корпус недоступен, сохранять статус NOT RUN и использовать другой научный набор для нового, отдельно названного эксперимента. Не ждать полного понимания языка для структурированного теста ядра; полный языковой тест остаётся на R09. На R08 рассмотреть ARC-AGI-2, на R09–R10 постепенно полный пакет. В этой задаче выполнено исследование источников и проба доступа, не обучение II и не прогон бенчмарков.

## Первый внешний структурированный пилот R07.2
[Spectrum Population](https://github.com/totucuong/spectrum/tree/77628c14251f3078b83a505260d71e46ec56775b/data/population) реально проверен на подготовленной выборке (293 объекта), локальный split, не официальный leaderboard. [Отчёт и ограничения](../experiments/R07-2/README.md). Отдельно научные ориентиры Data Fusion и Selective Classification. FEVER/ProofWriter остаются NOT RUN; найденные HF structured mirrors — кандидаты, не проверенная замена официального набора.

## R07.4: FOLIO
[Han et al. EMNLP 2024](https://aclanthology.org/2024.emnlp-main.1229/), версия v0.0 validation (204). Формальный режим A: 5/204 поддерживаемых; II 3/5, классический перебор 5/5, 199 unsupported. [Отчёт](../experiments/R07-4/README.md). Не официальный языковой benchmark и не сопоставимо с рейтингами LLM. Учесть [аудит аннотаций](https://arxiv.org/abs/2606.02837). Внешние FEVER/ProofWriter/LLM остаются NOT RUN.

## R08.4: ARC-AGI-2
[Ограниченный внешний пилот](../experiments/R08-4/README.md). Pinned public evaluation, 24/120 задач выбраны до чтения, 544 ручных преобразования, 0/24 exact tasks и 0/32 test grids, 96 задач NOT RUN. Не официальный full score; отсутствие предсказаний означает нулевое покрытие. Дальнейшее развитие на training split, независимый фиксированный тест после заморозки. LLM/FEVER/ProofWriter/FOLIO wider NOT RUN.

## R09.1: семантический разбор
[Attempto Controlled English](https://attempto.ifi.uzh.ch/), [COGS](https://aclanthology.org/2020.emnlp-main.731/), [SLOG](https://aclanthology.org/2023.emnlp-main.194/) — научные ориентиры. [Контролируемый пилот](../experiments/R09-1/README.md) выполнен на синтетической грамматике, внешние наборы NOT RUN. Exact-match и coverage на новых конструкциях, отдельная оценка языка и ответа в R09.2/4.

## R09.2: композиция и контекст
COGS/SLOG и [ReCOGS](https://aclanthology.org/2023.tacl-1.96/) — ориентиры для независимого теста структуры и семантики; [R09.2](../experiments/R09-2/README.md) выполнен на авторской синтетической грамматике. Внешние наборы NOT RUN; не выдавать 100% за benchmark.

## R09.3: проверяемый ответ
[ProofWriter](https://aclanthology.org/2021.findings-acl.317/) и [FOLIO](https://aclanthology.org/2024.emnlp-main.1229/) — ориентиры открытого мира и логического вывода; [R09.3](../experiments/R09-3/README.md) выполнен на синтетических мирах с ручным grounding. Внешние наборы NOT RUN, 100% статусов не официальный benchmark. R09.4 отдельно измеряет покрытие исходного языка, grounding, вывод и ответы.

## R09.4: исходный язык FOLIO
[FOLIO validation v0.0](https://github.com/Yale-LILY/FOLIO/blob/5d7bb84c7edab3fb358e057d2807f19cf5cf5e2d/data/v0.0/folio-validation.jsonl), Git blob 06244bd10b37eac73cba7aca6c336e96011ace58, 204 задачи. Реальный VPS запуск [R09.4](../experiments/R09-4/README.md), исходные 1088 посылок и 204 заключения без формальных аннотаций/меток; 0 разобрано, 0/204 прошли grounding. End-to-end NOT RUN, не официальный score. COGS/SLOG/ProofWriter/FEVER/внешние LLM NOT RUN. R10: сначала малый пилот приобретения знаний и языка, тесты удержания и обобщения; масштабирование только после измеримых ворот.

## R10.1: образовательный протокол
[Протокол](../experiments/R10-1/README.md). COGS pinned commit 165a7b669eade971fa47bf568a2e51925360fed8, MIT, train 24155 lines, dev/test/gen metadata only; learner/benchmark NOT RUN. Wikidata structured CC0, SCAN and UD English EWT candidates (conditions of underlying text separately). Holdout pairs and labels separated, final seed after freeze. Не смешивать учебные и оценочные данные; контроль ресурсов и качества перед ростом корпуса.

## R10.2: малый обучаемый пилот
[R10.2](../experiments/R10-2/README.md), supervised fixed four-token grammar, new pairs held out. 312/312 known, 24/24 unknown refusal, 421 B serialized state. COGS/SCAN/SLOG/LLM NOT RUN; not raw language benchmark; raw R09.2 coverage comparison only. R10.3 structured knowledge next.

## R10.3: структурированный импорт
[R10.3](../experiments/R10-3/README.md) reuses the already pinned R06.6d projection (688 Wikidata-derived P31/P279, source commit 7d61c432ab14f78faad67be10ec2df175c2476f4). File-level provenance, unknown dump date, artificial time and conflict controls only. Exact import/roundtrip not a truth or natural-language benchmark. No new corpus, external benchmarks remain NOT RUN; mass NO-GO.

## R10.4: удержание и внешний языковой gate
[R10.4](../experiments/R10-4/README.md): reuse pinned R06.6d projection, synthetic revision only. COGS commit 165a7b669eade971fa47bf568a2e51925360fed8, data/dev.tsv blob a1b43fa194defad85fe8e3bbcfbae2f6d10e56ee, raw 3000 sentences, 0 accepted. No COGS training, gold conversion, official score, test/gen evaluation or LLM comparison. Not an accuracy benchmark; mass education NO-GO.

## R10.5: решение о масштабировании
[R10.5](../experiments/R10-5/README.md) synthetic capacity only, not new external dataset. Prior FOLIO 0/1292 and COGS dev 0/3000 raw coverage, official score NOT RUN. Mass education NO-GO. Proposed next bounded study: pinned COGS train only for acquisition, dev/test/gen separated, coverage/exact/refusal reported; no external model comparison or training run yet.

## COGS-pilot: первая обучаемая оценка
[Отчёт](../experiments/COGS-pilot/README.md), [COGS](https://aclanthology.org/2020.emnlp-main.731/) pinned 165a7b669eade971fa47bf568a2e51925360fed8. Generated English; fit train only, raw sentences to predictor, labels to separate scorer. Strict string LF exact dev/test/gen 86.63/86.77/42.66%, full denominators incl refusals, 21 category breakdown in log. Original OpenNMT scorer/models and semantic equivalence, stronger parser/LLM comparisons NOT RUN. Gen now exposed, do not claim independent untouched evaluation on repeated runs. ReCOGS and other external evaluations remain open.

## COGS-composition: повторная сравнительная оценка
[Отчёт](../experiments/COGS-composition/README.md). Same pinned COGS generated English, train-only fit and separate unchanged strict LF scorer. Primitive-only gen 62.91%, composition 73.25% (15383/21000), dev/test 88.47/88.63%; structural 1724/3000. Public dev/test/gen known from prior report; not untouched independent evaluation. [AM parser](https://aclanthology.org/2022.starsem-1.4/), [SLOG](https://aclanthology.org/2023.emnlp-main.194/), [ReCOGS](https://aclanthology.org/2023.tacl-1.96/) research references only; no reproduced external parser scores or LLM comparisons. Need independent tests and integration.

## COGS-clauses: вложенные конструкции
[Отчёт](../experiments/COGS-clauses/README.md). Same pinned COGS, train-only fit and separate strict LF scorer. Clause gen 77.27% (16227/21000), CP recursion 629/1000; guard 71.51%, 22 errors vs 58, over-refusal. Public comparative evaluation; no official scorer, external parser reproduction, independent natural-language tests, SLOG/ReCOGS or LLM comparison. Mass NO-GO.

SLOG-transfer (R09/R10): [отчёт](../experiments/SLOG-transfer/README.md), frozen COGS-trained zero-shot SLOG COGS-LF test/gen repair exact 2699/4046 (66.71%), 4677/17000 (27.51%), wrong 3/80, refused 1344/12243. Zero exact normalized sentence overlap with COGS train; related benchmark, not independent design. Three paired repairs, no previously exact changes; 11/17 structural categories 0 coverage. State 468630 B. Official scorer, role-shift challenge, strong external baseline and integration NOT RUN. Structural syntax next; mass NO-GO.

SLOG-relative (R09/R10): [отчёт](../experiments/SLOG-relative/README.md), hand-designed recursive object-gap relative fallback. SLOG test/gen strict exact 2947/4046, 7436/17000, wrong 3/80, refused 1096/9484; paired +248/+2759 exact, no previously accepted changes. Center embedding 2000/2000 gen, COGS gen unchanged 17505/21000. All 80 strict SLOG gen mismatches case-only; strict score retained. Seven controls PASS, state 468630 B unchanged (not total runtime footprint). Public regression, independent evaluation and integration NOT RUN; questions/other gaps next, mass NO-GO.

SLOG-questions (R09/R10): [отчёт](../experiments/SLOG-questions/README.md), hand-designed wh-gap binding via declarative reconstruction. SLOG test/gen strict exact 3237/4046, 12187/17000 (71.69%), wrong 3/85, refused 806/4728. Paired +290/+4751 exact, five new case-only mismatches, no prior accepted changes. COGS gen unchanged 17505/21000. Six controls PASS, learned state 468630 B unchanged. Public regression, independent evaluation and knowledge query execution NOT RUN; mass NO-GO.

SLOG-relative-gaps (R09/R10): [отчёт](../experiments/SLOG-relative-gaps/README.md), bounded subject/recipient relative-gap reconstruction. SLOG test/gen strict exact 3451/4046, 13642/17000 (80.25%), wrong 4/109, refused 591/3249. Paired +214/+1455 exact, +1/+24 wrong (new gen errors differ in atom content, boundary ambiguity), no previous accepted changes. COGS gen unchanged 17505/21000. Six controls PASS, learned state 468630 B unchanged. Experimental variant only; independent evaluation and integration NOT RUN; mass NO-GO.

SLOG-boundaries (R09/R10): [отчёт](../experiments/SLOG-boundaries/README.md), восстановление одноаргументных конструкций по train evidence и проверка наблюдавшихся ролей. Frames: SLOG test/gen strict exact 3547/4046, 13890/17000 (81.71%), wrong 4/90, refused 495/3020. Gen +248 exact, -19 wrong net, 4 new wrong; 85 case-only mismatches, 5 non-case; no prior exact changes. COGS gen unchanged 17505/21000. Six controls PASS, learned state 468630 B unchanged. Public regression, independent evaluation and integration NOT RUN; mass NO-GO.

BABI-event-memory (R09/R10): [отчёт](../experiments/BABI-event-memory/README.md), standalone event memory and query binding on fresh bAbI v1.2 QA5 test. Frozen raw parser 0/1000; train-vocabulary adapted and direct baseline both 820 exact/2 wrong/178 refused, 820 support ID matches. Ten controls PASS; state 468823 B, not full memory footprint. External synthetic QA, not zero-shot adapted, no advantage over simple baseline; native integration, persistence and independent role-shift challenge NOT RUN. Mass NO-GO.

BABI-multifact (R09/R10): [отчёт](../experiments/BABI-multifact/README.md), new bAbI QA2 test, train-informed manual grounding and native two-fact temporal replay with independent backward evidence verification. 4398 facts, 1000/1000 answers and gold support sets exact, Python baseline paired parity, 12 controls and UBSan PASS. Native query+verification p50/p95/p99 5410/11300/25061 ns, RSS 4172 KiB. No general learned reasoning, conflict test, transfer snapshot or COGS integration; longer chains and independent validation next. Mass NO-GO.
