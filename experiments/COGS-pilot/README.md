# COGS pilot — обучаемое семантическое преобразование (R09/R10)

База 96536f5e0925cf5bb0d81117ed16a3a59ac9d993, #44/#49. Гипотеза: обучаемые позиционно выровненные лексические соответствия и шаблоны LF дают перенос на новые предложения лучше запоминания целых строк. Это опубликованный синтетический английский benchmark, не корпус естественной речи и не обучение фактам мира.

## Данные и протокол
[COGS, Kim & Linzen 2020](https://aclanthology.org/2020.emnlp-main.731/), [репозиторий](https://github.com/najoungkim/COGS/tree/165a7b669eade971fa47bf568a2e51925360fed8), MIT, pinned commit 165a7b669eade971fa47bf568a2e51925360fed8. Хэши train/dev/test/gen проверены скриптом. Train 24155, dev/test 3000 each, gen 21000; все строки оценочных частей, по 1000 на 21 категорию gen. Gen включает исправление 2022-09-13. R10.4 ранее проверял только coverage dev другого механизма; не повтор того теста. До разработки прочитаны примеры train и документация. Код заморожен до первого прогона нового механизма на оценочных частях. Dev/test/gen ранее публичны, не независимый скрытый holdout; dev ранее использовался для coverage R10.4. Train-only fit, отдельный predictor получает только текст первой колонки, scorer отдельно получает LF и category. Никакого подбора после прогона. Детерминированный алгоритм, seed не требуется.

COGS использует exact match LF; здесь собственный строгий строковый scorer без нормализации, отказ считается неуспехом по всем примерам. Оригинальные OpenNMT модели/скрипты оценки не запускались, это не воспроизведение опубликованного leaderboard. README источника рекомендует оценивать категории gen отдельно; все категории отражены в results.txt. ReCOGS [Wu et al. 2023](https://aclanthology.org/2023.tacl-1.96/) показывает ограничения строкового LF сравнения; семантическая эквивалентность иных LF не измерялась. Сильные парсеры, нейросети и LLM NOT RUN; не заявлять превосходство над ними.

## Алгоритм
Заданы формат LF, индекс x _ i как позиция слова, классы N/V/P, регулярные выражения атомов и констант имён, токенизация по пробелу и регистр. Из размеченного train приобретаются surface-role -> lemma, позиционные шаблоны LF и ключи шаблонов; служебные слова и невыравненные части остаются литералами. Контроль roundtrip выровненного LF. 24012/24155 выровнены, 143 пропущены; 668 лексических соответствий, 1416 patterns, 1431 LF variants. Trie строится при загрузке. При predict допустимые шаблоны подставляют приобретённые леммы; единственный уникальный LF выдаётся, неоднозначность/непокрытие/лимит отклоняются. Не рекурсивный parser, не обучение без разметки, не grounding в существующей памяти. Нельзя считать все неотклонённые ответы истинными. Baseline memorize хранит полные train sentences + LF; 0 совпадений всех контрольных частей; слабый эталон, не сильная современная система.

## Результаты (один VPS прогон)
| Split | Total | Exact | Wrong | Refused | Coverage |
|---|---:|---:|---:|---:|---:|
|dev|3000|2599|2|399|2601|
|test|3000|2603|2|395|2605|
|gen|21000|8958|57|11985|9015|

Exact/total 86.63%, 86.77%, 42.66%; exact/answered 99.92%, 99.92%, 99.37%. Gen: structural cp_recursion/pp_recursion/obj_pp_to_subj_pp each 0/1000; five prim_to_* categories also 0/1000; three verb-role shift categories 24/6/6 exact, 13/21/21 wrong, primary errors. Active_to_passive 999/1000, passive_to_active 959/1000. All 21 breakdowns in log. Four toy controls (transfer, unknown word, malformed length, ambiguity), py_compile PASS. Not proof of safety or universal semantics. External generalization remains inadequate.

Python 3.14.4 VPS AMD EPYC-Rome x86_64. Model JSON 437917 B, memo 3905735 B before wrapper (~8.92x smaller); includes learned lexicon/templates/counts, excludes Python/runtime/trie which is rebuilt, code, training data and other II components. Fit 774231721 ns and 45884 KiB RSS include both models, parsing/serialization. Test template batch 58438526 ns/3000 (~19.48 us/item), RSS 20544 KiB; gen 264490138 ns/21000 (~12.59 us/item), RSS 26648 KiB. Timer excludes startup/load/write, not single request latency. Memo faster but no useful coverage. One measurement, no cold/concurrent/energy profile.

## Reproduce
From II root: bash experiments/COGS-pilot/run.sh /path/to/COGS (pinned commit, no checkout needed). Python 3, GNU time, git; hashes in script and frozen.txt. Temporary models and predictions removed; results include aggregate and per-category score, no redistribution of dataset. Compare counts, not times.

## Decision
GO limited follow-up within R09/R10: lexical primitives and verb-role disambiguation, compositional construction beyond full-sentence templates. Use train-only development and predeclared evaluation; current public gen results inform next hypothesis and are no longer untouched. Need genuinely independent evaluation before generalization claims, then grounding and integration with evidence/reasoning. No new roadmap number or fundamental architecture change. Mass education NO-GO.
