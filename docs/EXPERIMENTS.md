# Реестр экспериментов

Исторические результаты из чата, сверенные с доступными локальными архивами по именам; перенос исторических исходников и сырых данных отменён по решению владельца от 2026-12-14. Архивы остаются вне GitHub; контрольные суммы сохранены. Не считать эту запись независимым повторным прогоном.

| Этап | Артефакт | Вывод и ограничения |
|---|---|---|
| R-03.1–2 | R03-pattern-experiments.zip; benchmark.py | Сжатие синтетических числовых рядов правилами и исключениями; не произвольные знания |
| R-03.3 | R03-3-cognitive-experiment.zip | Ограниченный синтез целочисленных выражений и повторное использование навыков |
| R-03.4 | R03-4-attention-experiment.zip | Индекс/прямое восстановление для известного семейства до 1 млн правил; не общий семантический поиск |
| R-03.5 | R03-5-metareasoning-experiment.zip | 2 000 запросов совпали с эталоном; выбор стратегий из заданных |
| R-03.6 | R03-6-integrated-core.zip | Python/SQLite/NumPy, 5 002 правила, 253/253 совпадений; локальные версии и read-only флаг |
| Аудит | R03-6-performance-audit.zip | Выявлены издержки Python и полного перебора; на 100 тыс. правил специализированный алгоритм существенно быстрее |
| R-03.6.1 | R03-6-1-extreme-performance.zip | 1 млн простых правил и индексы 26,7 МиБ; C++20, специализированные семейства |
| R-03.6.2 | R03-6-2-extreme-memory.zip | 100 млн идентификаторов в фиксированной вселенной 2^27, 16 МиБ битовая карта; не 100 млн произвольных знаний |
| R-03.6.3 | R03-6-3-extreme-cognitive.zip | Ограниченный синтез, регистровый байткод, перенос опыта; интеграция через Python |
| R-03.6.4 | R03-6-4-native-core.zip | Нативное объединение; три формата каталога, 300 тыс. запросов за прогон, пять прогонов и UBSan |

## R-03.6.4 — зафиксированная сводка
AMD EPYC 9V74, GCC 14.2, один поток, локальная среда, не VPS. Медианы пяти прогонов: полный прогон 571,852 мс; перенос навыка 34,362 мкс против 1 771,48 мкс без переноса; пересмотр 33,321 мкс. p99: закономерность 61 нс, список 230 нс, bitmap 411 нс. 100k/1M/5M синтетических идентификаторов в отдельных каталогах. Пиковая RSS полного прогона около 66,7 МиБ. Ограничения: разные распределения каталогов, не все прежние форматы интегрированы, синтез ограничен, библиотека именованных навыков мала, нет доказательства универсального качества. Полное исходное описание в локальном архиве.

## Проверка исторических артефактов перед отменой импорта
По отчёту локальной проверки в #1: 10/10 SHA-256 архивов совпали, 112/112 исходных файлов сверены, чистая локальная сборка R-03.6.4 из подготовленного патча прошла тесты (528,81 мс, RSS 68 332 КиБ). Патч не загружен, прогон не является GitHub CI. Старые исследования не повторяем без необходимости.

## Формат будущего отчёта
ID, гипотеза, точный commit, исходники/команда, окружение, входы, эталон, результаты и сырые логи, ограничения, решение, следующий этап. Для новых отчётов связывать issue и PR.

## R-03.7
[Отчёт, новый тест и сырые данные](../experiments/R03-7/README.md). 10 млн синтетических ID в 16 МиБ, p99 0,381 us, 300000/300000 запросов; отдельно 6 синтезированных формул (12000 held-out), 6000 проверок пересмотра, 4 смешанных проверки, подготовленные именованные программы до 10000. Неиндексный поиск и выбор макросов остаются линейными. Не универсальный интеллект. Старые исходники не импортированы.

## R-04.1
[Самостоятельный прототип объектов и понятий](../experiments/R04-1/README.md). C++20, различение идентичности и имени, явное членство, Unknown вместо ложного отрицания. 1000/1000 проверок членства, 100/100 совпадений ID, 9 отклонённых операций; обычный и UBSan PASS локально. Не автоматическое понимание или обучение; не интегрирован с числовым ядром.

## R-04.2
[Исходник, отчёт и тесты](../experiments/R04-2/README.md). Явные одиночные свойства bool/int64/text; Unknown, Known, Conflict; 3000/3000 проверок статуса и значений (750/1453/797), 8 отклонений. GCC 14.2, обычная и UBSan сборка PASS, регрессия R04-1 PASS после выделения общей реализации Memory. Локальные тесты, не CI. Не проверка истинности; источники, время, множественные свойства, персистентность и разрешение конфликтов ещё не реализованы.

## R-04.3
[Исходник, отчёт и тесты](../experiments/R04-3/README.md). Типизированные направленные отношения; четыре состояния свидетельств, включая отрицание и конфликт. 4800/4800 проверок, 8 отклонений; локальные -Werror и UBSan PASS. Явные синтетические наблюдения, без автоматического вывода или временного контекста; производительность не измерялась.

## R-04.4
[Исходник, отчёт и тесты](../experiments/R04-4/README.md). Явная схема действия, идентичность события, роли участников, необязательное время (замкнутые интервалы). 100/100 записей, 10000/10000 сравнений времени, 11 отклонений; локальные -Werror и UBSan PASS. Не причинный вывод, не понимание языка; предыдущий код не изменялся, производительность не измерялась.

## R-04.5
[Исходник, отчёт и тесты](../experiments/R04-5/README.md). Явная ациклическая двоичная структурная модель, условные наблюдения и одиночные вмешательства. 100 моделей, 25600/25600 проверок, 7 отклонений; локальные -Werror и UBSan PASS. Общая причина, цепочка, необходимые/достаточные условия. Не обнаружение причин из данных; экспоненциальный перебор с ограничением числа корней; производительность не измерялась, с событиями не интегрировано.

## R-04.6
[Исходник, отчёт и тесты](../experiments/R04-6/README.md). Положительные пропозициональные правила Хорна, очередь новых фактов, индекс предпосылок, проверяемые основания, бюджет распространения. 200 наборов, 1600/1600 сравнений с семантическим эталоном, 1215 проверок доказательств, 1600 проверок частичного вывода, 4 неверных доказательства и 5 некорректных операций отклонены. Локальные -Werror и UBSan PASS. Не общий логический вывод; нет отрицания, исключений и интеграции, производительность не измерялась.

## R-04.7
[Исходник, отчёт и тесты](../experiments/R04-7/README.md). Независимые знаки свидетельств, послойные исключения, пересмотр полного замыкания и проверка оснований. 200 моделей, 600 снимков, 3600/3600 состояний по эталону, 4896 проверок доказательств, 6 некорректных операций и 1 поддельное доказательство отклонены. Локальные -Werror и UBSan PASS. Строгие правила могут распространять конфликтующую поддержку; нет автоматического разрешения конфликтов, инкрементальности, бюджета и измерений производительности.

## R-04.8
[Исходник, отчёт и тесты](../experiments/R04-8/README.md). Переиспользованы реальные компоненты R04.1–7 в одном процессе с общей идентичностью и явным grounding. 384 сценария, 1536/1536 сравнений, 2146 проверок оснований, пересмотр и изоляция одноимённых объектов PASS. 6 регрессий после механического выделения заголовков PASS; интеграция -Werror и UBSan PASS локально. Не универсальный формат, не автоматический grounding, не интеграция с R03, скорость/RAM не измерялись.

## R-05.1
[Исходник, отчёт и тесты](../experiments/R05-1/README.md). Фиксированный цикл кандидата, вычисления и проверки суммы; разрешённые операции, бюджет вызовов, явные статусы и трасса. 28224/28224 сценариев, 1225 проверенных ответов, 392 отклонения неверного кандидата; 3 некорректных входа и 3 граничных случая. Локальные -Werror и UBSan PASS. Не универсальный выбор или интеграция, ресурсы не измерялись.

## R-05.2a
[Исходник, отчёт и тесты](../experiments/R05-2a/README.md). 4 стратегии поиска; калибровка 4000, heldout/shift по 12000 задач, 96000 проверок ответов, 102400 масок/бюджетов. Adaptive -33.14% сравнений против Binary на heldout, практически равен Hint, уступает Binary при смене распределения. p50 40 ns, p99 100 ns; один локальный замер O2, не доказательство ускорения. RSS полного процесса 2628 КиБ, -Werror и UBSan PASS. R-05.2b — выбор между извлечением, вычислением и логическим выводом; этап R05.2 не закрыт.

## R-05.2b
[Исходник, отчёт и тесты](../experiments/R05-2b/README.md). Цепочки с четырьмя состояниями свидетельств, Recall/Compute/Infer (R04.6) с проверкой. 143360/143360 комбинаций ограничений; 12000 задач x 4 стратегии x 5 повторов, все классификации совпали с эталоном. Пакетные медианы 2.697/2.268/40.460/2.533 мс; прямой метод дешевле общего вывода на этих цепочках. RSS процесса 3028 КиБ; -Werror и UBSan PASS. Бюджет вызовов не внутренние затраты, кандидаты синтетические, селектор не превзошёл Compute first. R05.2 завершён как эксперимент, следующий R05.3.

## R-05.3
[Исходник, отчёт и тесты](../experiments/R05-3/README.md). Явный DAG, ленивые зависимости, memo в пределах запроса, бюджет посещений, Unknown/Overflow/Budget. 1000/1000 сравнений с топологическим эталоном, 25000 бюджетных сценариев, 3 отклонения; -Werror и UBSan PASS локально. Специальный граф 18 уровней: 19 против 524287 обработок узлов без memo, не замер времени. Нет автоматического построения плана или интеграции. Следующий R05.4.

## R-05.4
[Исходник, отчёт и тесты](../experiments/R05-4/README.md). Оригинальный локальный R03.6.4 (без импорта архива), R04.1/2/3/6 и R05.3 в одном ограниченном сценарии. 4608/4608 сравнений, 128 числовых ответов на входах вне обучения/валидации, контроль версии, снимка, диапазона и read-only PASS. Навык 17 байт, эталон 1024 байта, RSS всего процесса 2180 КиБ, обычная и UBSan сборка PASS локально. Бюджет композиции, не всего цикла; нет универсального хранилища, автоматического выбора/декомпозиции или независимой оценки. Скорость не измерялась.

## R-05.5
[Отчёт, исходник и сырые замеры](../experiments/R05-5/README.md). Замороженный R05.4, шесть семейств, 22+8 отрицательных примеров, положительный heldout. 5/6 навыков синтезированы, 3/6 полностью обобщились; raw 2134/3200 на полученных навыках, 427/768 проверенных чисел, 341 отказ (128 в обвязке), 0 неверных выданных чисел на этой выборке. Cube: 12000/12000 совпадений статусов/ответов с таблицей, 5 пакетных повторов; p50/p99 591/812 нс (ответы 701/832), 7.139 мс против 0.110 мс у таблицы, RSS ответа 1924 КиБ обоих, всего эксперимента 4632 КиБ. UBSan PASS. Энергия и внешняя независимая оценка не измерены. GO исследования, не универсальный ИИ. R06 — обобщение и покрытие при проверяемости.

## R-06.1
[Протокол, генератор и журнал](../experiments/R06-1/README.md). 12 семейств, по 48 функций и 3072 контрольных точки на seed, 8+14+8 раскрытых пар, раздельные пул/валидация/тест. Два публичных seed: 96 различных функций, 6144 точки, структурные проверки, детерминированность и 6 граничных контролей PASS, Python 3.13.5, py_compile PASS. Метрики R05.5 взяты из отчёта, прогоны не повторялись. Не результат обучения, не независимое внешнее сравнение. Новый seed для R06.5 после заморозки реализации; метки только оценщику. Следующий R06.2.

## R-06.2
[Исходник, отчёт и журнал](../experiments/R06-2/README.md). Конечная символическая грамматика, сохранение альтернатив, выбор разделяющего наблюдения, прогноз при единогласии. Development 70601, 48 задач x 64 точки, по 30 наблюдений; active 2835/3072 против passive 2810/3072, 0 неверных чисел у обоих, 40/48 против 39/48 полностью решённых функций. Выбор/фильтрация/валидация 3.569 против 0.150 с; общий RSS Python 100620 КиБ. Слабый выигрыш качества, высокая цена; не независимая оценка и не новый C++ core. Следующий R06.3.

## R-06.3
[Отчёт, исходник, логи](../experiments/R06-3/README.md). Целочисленное решение коэффициентов после 22 наблюдений, проверка на 8 дополнительных, расширение грамматики при отсутствии решения, явные статусы и версии. Development 70601: base 2789/3072, expand 2981/3072 (97.04%), 91 отказ, 0 неверных чисел. 513 сравнений фиттера, пересмотр, снимки, отказ при отсутствии гипотезы PASS. Expand обучение 0.038718 с, JSON 20320 байт для 48 навыков с наблюдениями, RSS всего Python процесса 98316 КиБ. Известная выборка, ручная грамматика, без независимой оценки и интеграции C++. Следующий R06.4.

## R-06.4
[Исходник, отчёт и логи](../experiments/R06-4/README.md). Шесть реально приобретённых источников (180 наблюдений), 48 специальных целей, 3072 контрольных точки на режим/бюджет. 16 наблюдений: cold 512, transfer/handcrafted 1920; 30: cold 512, transfer/handcrafted 2560; 0 неверных чисел, остальное отказы. 768 проверок источников, 3072 восстановления ссылок, версии PASS. Shared JSON 22399 против наивного inline 44058 байт, не полный размер ядра. Handcrafted быстрее; RSS полного Python процесса 97440 КиБ. Не исходный benchmark R06.1, не универсальный перенос. Следующий R06.5.

## R-06.5
[Протокол, адаптеры, сырые агрегаты](../experiments/R06-5/README.md). Seed 11684307885304698988 после локальной заморозки, 48 новых функций известных классов, 3072 точки на 7 режимов. Native 192, polynomial 1280, passive/active 2780, expand/transfer/handcrafted 3020 правильных, 0 неверных чисел. Expand 37.822 мс обучения, p50/p99 выданных прогнозов 430/2474 нс, RSS 97300 КиБ, снимок 20210 байт. Не независимая внешняя оценка; ChatGPT/Claude/DeepSeek NOT RUN. Следующий R06.6.

## R-06.6a
[Исходник, фиксированная проекция Wikidata и журналы](../experiments/R06-6a/README.md). Публичный исследовательский снимок q-maze/wikidatatools, 699 уникальных троек четырёх свойств, 405 сущностей. Fixed 8876, Compact 6252, gzip 3699 байт с provenance. 24000 запросов, 1620 сравнений вывода, 699 точных восстановлений на формат; 52 дополнительные логические пары. Compact p50/p95/p99 3.135/4.797/7.532 мкс, Fixed 2.514/3.115/14.302; один тёплый локальный прогон. RSS всего Python процесса 98068 КиБ. py_compile PASS. Не полный Wikidata, не проверка истинности, реальных конфликтов или масштаба. Следующий R06.6b.

## R-06.6b
[Исходник, отчёт, сырой JSON](../experiments/R06-6b/README.md). Пять закреплённых Wikidata-derived наборов, 76735 валидных строк, 76206 уникальных троек, 529 дубликатов, 27986 сущностей, 115 свойств. Маска происхождения по файлам, реальных multi-source троек нет. Три масштаба, 180000 проверок запросов, полный roundtrip и синтетическая пересборка PASS. Максимум: Fixed 991424, Group 704013, Block32 419057 байт; медианы 20k запросов 59/64/296 мс, 5 повторов. V8 isolate, Date.now, RSS/gzip/p95/p99/энергия/масштабирование вывода NOT RUN. Нативная обвязка не запускалась. Следующий R06.6c.

## R-06.6c
[Исходники, отчёт и журналы](../experiments/R06-6c/README.md). Native C++: 699 real и 89472 synthetic, 6 форматов на набор, 240000 сравнений запросов, UBSan mode 99 ещё 40000 PASS. Real block8 5427 vs Fixed 9334 B, p50/p99 111/231 ns, RSS полного процесса 2304 КиБ; synthetic 440842 vs 1163385 B, 170/391 ns, RSS 9204 КиБ. Gzip меньше; адаптация не улучшила размер block8. Полная реальная выборка 76206: вывод V8 55972/55972, 52 дополнительные пары, 448 синтетических контролей свидетельств. Native полный real NOT RUN (DNS), точечная постоянная правка и зависимые выводы не реализованы. R06.6d следующий.

## R-06.6d
[Исходник, проекция, сырые журналы](../experiments/R06-6d/README.md). Полная двухсвойственная проекция 688 реальных P31/P279, 452 сущности. C++20: 408608 сравнений всех пар, 78440 после правок, 52/52 устаревших доказательства отклонены, 105 изменений, journal 2784 B, RSS процесса 2176 КиБ, обычная сборка и UBSan PASS. Синтетические контроли альтернатив, конфликтов, отсутствия и replay. Нет интеграции с блоковым форматом, гарантии fsync/crash safety, истинности источников; полный native 76206 NOT RUN. R06.6-native-full открыто; далее R07.1.

## R-07.1
[Исходник, отчёт и журналы](../experiments/R07-1/README.md). Научные ориентиры Belnap, W3C PROV-DM, bitemporal semantics. C++20, 1000 синтетических свидетельств, seed 70701, 49152 сравнений всех списков ID, 25888 проверок активных свидетельств, 7 отказов, UBSan PASS. Indexed/scan медиана 20k 2.366/16.907 мс; p50/p95/p99 131/220/261 vs 791/941/1141 нс. RSS общего процесса 2516 КиБ, payload 36000 B не полная память. Не внешний benchmark, не истинность источников, не постоянное хранилище. Далее R07.2.

## R-07.2
[Исходник, отчёт, агрегированные результаты](../experiments/R07-2/README.md). Spectrum Population 1035 утверждений, 293 объекта, 636 ID источников; split 175/59/59. Weighted 53 correct, 5 wrong, 1 refusal против raw 44/5/10 без порога. Ни один порог не прошёл эмпирическую валидацию 5% risk и >=20 ответов. Synthetic known-copy controls PASS; weighted copied 1847/58/95 с порогом, shift 1439/274/287. V8 isolate, ресурсы NOT RUN, не C++ интеграция и не официальный benchmark. Не гарантия достоверности. Далее R07.3.

## R-07.3
[Исходник, отчёт и журналы](../experiments/R07-3/README.md). C++20, неизменённый Memory R07.1, 40 синтетических миров, 81920 status checks, 20684 proof checks PASS. 17360 повторных проверок при asof+1: 16296 сохранены, 1064 отклонены. Ручные контроли альтернатив, конфликтов, истечения и поддельных ссылок; UBSan PASS. RSS всего процесса 1664 КиБ, elapsed 0.14 с. Не latency запроса, не официальный benchmark, ограниченный ациклический фрагмент. R07.4 следующий.

## R-07.4
[Исходник, адаптер FOLIO, отчёт и журналы](../experiments/R07-4/README.md). C++20, seed 229989802 после локальной заморозки, 60 миров, 192000 состояний PASS, direct 4457/timeless 130124 mismatches, 4991+4991 proof checks, 141 stale rejected. p50/p99 derive 32 states+DAG 7421/55413 ns vs state-only scan 4667/11287, proof recheck 7131/55844, RSS полного процесса 1792 КиБ. FOLIO v0.0 public validation: 5/204 supported, 3/5 II vs classical 5/5, full correct/all 3/204, не полный языковой тест. UBSan PASS. R07.2 criterion, wider logic, full memory, LLM/ProofWriter/FEVER остаются открытыми. Далее R08.

## R-08.1
[Исходник, отчёт и журналы](../experiments/R08-1/README.md). C++20, 12288 сравнений допуска, статуса, значения и бюджета, 6534 арифметические проверки, 28 ручных, UBSan PASS. Неизменённые R07.1/R07.3. Фиксированный диспетчер, RSS процесса 1664 КиБ, latency NOT RUN. Не внешний benchmark, не адаптивность. R08.2 следующий.

## R-08.2
[Исходник, отчёт, журналы](../experiments/R08-2/README.md). C++20, seed 1772147824 после локальной заморозки, 18000 сравнений и 6 контролей, UBSan PASS. Full classical 1694 совпадения у всех, 106 unsupported; tight 223 vs 732/732, без ошибок относительно эталона. Full batch median 15.213/4.341/5.379 ms (original/reduced/selector), RSS процесса 9344 КиБ. Correct означает статус+значение, не все однозначные ответы. Селектор не превосходит always reduced по пакетному времени. Внешние тесты NOT RUN. R08.3 следующий.

## R-08.3
[Исходник, отчёт, журналы](../experiments/R08-3/README.md). C++20 standalone, seed 3191096492 после фиксации, 9000 задач x3, 11 ручных контролей, UBSan PASS. Exact 1883/2231/2298, decisive 1290/1427/1494, wrong 0. Calls 2944/3516/2997, assignments 28479/29891/21366, records 3244/3728/1848. План лучше пересмотра; RSS процесса 4224 КиБ, elapsed 0.02 с, wall-time advantage NOT PROVEN. Fetch локальный дополнительный набор, не интернет, полнота задана. Интеграция и внешний benchmark NOT RUN. R08.4 следующий.

## R-08.4
[Исходники, отчёт, логи](../experiments/R08-4/README.md). C++20 unchanged R08.3, seed 3479114521, 12000 новых задач x3, UBSan PASS. Tight exact 1818/3409/3831, generous 3643/6000/6000; generous batch 4.836/5.078/4.107 ms, RSS процесса 4080 KiB. ARC-AGI-2 24 заранее выбранных public tasks, 32 test outputs, 544 шаблона, 0 решений, 32 отказа, остальные 96 NOT RUN. V8 pilot, не leaderboard. R08 локально завершён; integration, ARC wider, LLM и R06/R07 ограничения открыты. Далее R09.

## R-09.1
[Исходник, отчёт, логи](../experiments/R09-1/README.md). C++20, seed 234984168 после локальной заморозки, 6000 синтетических Frame round-trips x2, basic 2018 correct, extended 6000, 0 wrong frame, 17 negative controls x2 и 4 manual PASS, UBSan PASS. Extended p50/p99 530/771 ns, RSS процесса 2436 KiB. Не внешний языковой benchmark, не общий parser. R09.2 следующий.

## R-09.2
[Исходник, отчёт, логи](../experiments/R09-2/README.md). C++20, seed 1737079818 после заморозки, 6000 синтетических документов x3, exact 1500/3000/6000, 0 wrong, 22 ручных контроля PASS, UBSan PASS. Mode 2 p50/p95/p99 2930/5180/6220 ns, RSS процесса 5584 KiB. VPS standalone, bounded conjunction, unique antecedent or refusal, не общий parser. Внешние COGS/SLOG и интеграция NOT RUN. Далее R09.3.

## R-09.3
[Исходник, отчёт, логи](../experiments/R09-3/README.md). C++20 VPS, seed 2356138059, 100 synthetic worlds, 6000 questions, exact 6000 vs direct 5950, 2054 verified proofs, 37 inferred without direct, 16 controls and UBSan PASS. Full p50/p95/p99 2470/4231/5900 ns, RSS процесса 4336 KiB. Ручной grounding четырёх атомов, два фиксированных правила, шаблонный ответ, no ingest. Независимые языковые бенчмарки и широкая интеграция NOT RUN. Далее R09.4.

## R-09.4
[Исходник, отчёт, логи](../experiments/R09-4/README.md). C++20 VPS, seed 1772107344, 512 synthetic worlds, 8192/8192 exact vs direct 8128, 4140 proofs, 8192 rendered checks, 12 controls, UBSan PASS. p50/p95/p99 2620/3980/8700 ns, RSS процесса 4464 KiB. FOLIO v0.0 raw language: 0/1088 premises, 0/204 conclusions parsed, 0/204 grounded tasks, end-to-end NOT RUN. R09 веха оценена; R10 протокол и пилот, NO-GO масштабного обучения без ворот качества.

## R-10.1
[Протокол, генератор и логи](../experiments/R10-1/README.md). VPS Python 3.14.4, seed 818616932, 960 train/336 dev/336 test, 40/13/13 disjoint pairs, five deterministic dataset hashes, 7 scorer controls PASS, py_compile PASS. COGS source pinned and train line count verified; learner and external benchmark NOT RUN. R10.2 next.

## R-10.2
[Исходник, отчёт, логи](../experiments/R10-2/README.md). VPS Python 3.14.4, seed 1106682856 after freeze; 960 train, dev/test 312 known +24 unknown each, factorized 312/312 both vs empty/memorize 0, 0 wrong, 24/24 unknown refused. 17 token bindings, 2 layouts, 421 vs 32646 state bytes; fit RSS 16892 KiB, test batch 735024 ns/336. R09.2 raw coverage 0/336, not equivalent trained baseline. Nine controls and py_compile PASS. Initial harness compile failure preserved, corrected before evaluation. External benchmarks/integration NOT RUN. R10.3 next.

## R-10.3
[Исходник, отчёт, логи](../experiments/R10-3/README.md). VPS C++20 GCC 15.2, reuse R07.1 evidence and R06.6d pinned 688 P31/P279; 4128 exact vs scan, 1376 witnesses, 144 synthetic temporal oracle, 9 invalid import unchanged state, 12 controls, UBSan PASS, projection export roundtrip exact. Import 526400 ns, p50/p95/p99 110/170/210 ns, RSS 4548 KiB. 15216 B export only, full snapshot NOT RUN, no new corpus or actual time/truth verification. R10.4 next.

## R-10.4
[Исходник, отчёт, логи](../experiments/R10-4/README.md). VPS C++20/Python, 688 retained triples, 64 synthetic additions, 816 evidence records, 7 sources, 9216 queries/4224 witnesses each before/after reload; 43602 B logical snapshot, canonical compare and 5 malformed controls PASS, UBSan PASS. Seed 3146950168, 12 alias lessons, old/alias 312/312 each, cold 0/312, unknown 24/24 refused, 703 B dictionary. COGS dev raw 0/3000 accepted, official score NOT RUN. Separate prototypes, no crash durability or integrated natural-language grounding. R10.5 gate assessment only.

## R-10.5
[Исходник, отчёт, логи](../experiments/R10-5/README.md). VPS C++20, seed 606454110 after freeze; 1k/10k/100k synthetic triples, 2 signed records each, complete logical reload and identity PASS, 60000 query checks +20000 UBSan at 1k. At 100k build/reload 54836429/147034644 ns, p50/p95/p99 1470/2720/3540 ns, RSS 28940 KiB, snapshot/gzip 7477860/1010775 B. One run, not full architecture, no learning or token scaling. Gate assessment: language FAIL (prior raw FOLIO/COGS 0%), integration/independent scores NOT RUN. Mass NO-GO, bounded R09/R10 language remediation next.

## COGS-pilot (R09/R10)
[Исходник, отчёт, логи](../experiments/COGS-pilot/README.md). VPS Python 3.14.4, pinned COGS train 24155/24012 aligned, 668 bindings, 1416 patterns, 1431 variants. Dev/test/gen exact 2599/3000, 2603/3000, 8958/21000, wrong 2/2/57, refusal 399/395/11985. Memorize 0 all splits. Model 437917 B vs memo 3905735 B, fit 774231721 ns includes both models, test batch 58438526 ns/3000, RSS 20544 KiB. 4 controls/py_compile PASS. Generated English, own strict LF scorer, official OpenNMT/stronger models NOT RUN. Structural categories 0/3000, no grounding or integration. Public evaluation exposed; next bounded primitives/roles/composition, mass NO-GO.

## COGS-composition (R09/R10)
[Исходник, отчёт, логи](../experiments/COGS-composition/README.md). VPS Python 3.14.4, pinned COGS train 24155; 143 primitives, 63 new bindings, learned prep/determiner inventory, hand-designed right-branching nominal PP composition. Primitive-only gen 13211/21000, composition dev/test/gen 2654/3000, 2659/3000, 15383/21000; wrong 2/2/58, refused 344/339/5559. Subject PP 756/1000, PP recursion 968/1000, CP recursion 0/1000. 4 controls/py_compile PASS. State 456533 B, fit 1000304801 ns/49676 KiB RSS, test batch 49523317 ns/3000, RSS 21952 KiB. Prior results reused; public comparative benchmark, no official scorer/stronger models, independent natural-language evaluation or grounding/integration. Mass NO-GO.

## COGS-clauses (R09/R10)
[Исходник, отчёт, логи](../experiments/COGS-clauses/README.md). VPS Python 3.14.4, pinned COGS train-only 24155 rows, 40 prefix bindings, 84 single-role lemmas (20 ambiguous). Clause fallback with shifted LF indices; optional role evidence guard. Dev/test/gen exact 2683/3000, 2687/3000, 16227/21000, wrong 2/2/58. Guard gen 15018 exact/22 wrong/5960 refused, not default. CP recursion 629/1000. State 459354 B, fit 1121472733 ns /49752 KiB peak RSS, test clause batch 58500243 ns /3000, RSS 22076 KiB. 6 controls and py_compile PASS. Reused baseline, repeated public comparative benchmark, no independent natural-language validation or grounding/integration. Mass NO-GO.

COGS-roles (R09/R10): [отчёт](../experiments/COGS-roles/README.md), train-only lexical role candidate resolution; dev/test/gen exact 2781/3000, 2789/3000, 17458/21000, wrong 2/2/58, refused 217/209/3484. Gen +1231 exact, state 468630 B, six controls and py_compile PASS. Comparative public regression, independent evaluation and grounding/integration NOT RUN. Mass NO-GO.

COGS-role-consistency (R09/R10): [отчёт](../experiments/COGS-role-consistency/README.md), post-hoc exploratory consistency check; repair dev/test/gen exact 2783/3000, 2791/3000, 17505/21000, wrong 0/0/11, refused 217/209/3484. Paired gen 47 wrong→exact, no prior exact changed. State unchanged 468630 B, +23% gen batch time; nine controls PASS. Independent evaluation and integration NOT RUN; mass NO-GO.

SLOG-transfer (R09/R10): [отчёт](../experiments/SLOG-transfer/README.md), frozen COGS-trained zero-shot SLOG COGS-LF test/gen repair exact 2699/4046 (66.71%), 4677/17000 (27.51%), wrong 3/80, refused 1344/12243. Zero exact normalized sentence overlap with COGS train; related benchmark, not independent design. Three paired repairs, no previously exact changes; 11/17 structural categories 0 coverage. State 468630 B. Official scorer, role-shift challenge, strong external baseline and integration NOT RUN. Structural syntax next; mass NO-GO.

SLOG-relative (R09/R10): [отчёт](../experiments/SLOG-relative/README.md), hand-designed recursive object-gap relative fallback. SLOG test/gen strict exact 2947/4046, 7436/17000, wrong 3/80, refused 1096/9484; paired +248/+2759 exact, no previously accepted changes. Center embedding 2000/2000 gen, COGS gen unchanged 17505/21000. All 80 strict SLOG gen mismatches case-only; strict score retained. Seven controls PASS, state 468630 B unchanged (not total runtime footprint). Public regression, independent evaluation and integration NOT RUN; questions/other gaps next, mass NO-GO.

SLOG-questions (R09/R10): [отчёт](../experiments/SLOG-questions/README.md), hand-designed wh-gap binding via declarative reconstruction. SLOG test/gen strict exact 3237/4046, 12187/17000 (71.69%), wrong 3/85, refused 806/4728. Paired +290/+4751 exact, five new case-only mismatches, no prior accepted changes. COGS gen unchanged 17505/21000. Six controls PASS, learned state 468630 B unchanged. Public regression, independent evaluation and knowledge query execution NOT RUN; mass NO-GO.

SLOG-relative-gaps (R09/R10): [отчёт](../experiments/SLOG-relative-gaps/README.md), bounded subject/recipient relative-gap reconstruction. SLOG test/gen strict exact 3451/4046, 13642/17000 (80.25%), wrong 4/109, refused 591/3249. Paired +214/+1455 exact, +1/+24 wrong (new gen errors differ in atom content, boundary ambiguity), no previous accepted changes. COGS gen unchanged 17505/21000. Six controls PASS, learned state 468630 B unchanged. Experimental variant only; independent evaluation and integration NOT RUN; mass NO-GO.

SLOG-boundaries (R09/R10): [отчёт](../experiments/SLOG-boundaries/README.md), восстановление одноаргументных конструкций по train evidence и проверка наблюдавшихся ролей. Frames: SLOG test/gen strict exact 3547/4046, 13890/17000 (81.71%), wrong 4/90, refused 495/3020. Gen +248 exact, -19 wrong net, 4 new wrong; 85 case-only mismatches, 5 non-case; no prior exact changes. COGS gen unchanged 17505/21000. Six controls PASS, learned state 468630 B unchanged. Public regression, independent evaluation and integration NOT RUN; mass NO-GO.

BABI-event-memory (R09/R10): [отчёт](../experiments/BABI-event-memory/README.md), standalone event memory and query binding on fresh bAbI v1.2 QA5 test. Frozen raw parser 0/1000; train-vocabulary adapted and direct baseline both 820 exact/2 wrong/178 refused, 820 support ID matches. Ten controls PASS; state 468823 B, not full memory footprint. External synthetic QA, not zero-shot adapted, no advantage over simple baseline; native integration, persistence and independent role-shift challenge NOT RUN. Mass NO-GO.

BABI-native-memory (R09/R10): [отчёт](../experiments/BABI-native-memory/README.md), Python language adapter → unchanged native R04.1/R04.4/R07.1 components. QA5 regression 1000/1000 paired identical to Python, 820 exact/2 wrong/178 refused, 822 internal checks, 820 support matches. Historical/withdrawal/scope controls 12/12, UBSan PASS. Native query+verification p50/p95/p99 1030/2340/3130 ns, RSS 4060 KiB, separate adapter 0.46 s batch/34016 KiB. Not end-to-end latency; durable memory, full core and independent validation NOT RUN. Mass NO-GO.

BABI-persistent-memory (R09/R10): [отчёт](../experiments/BABI-persistent-memory/README.md), canonical native event snapshot 29091 B, 200 scopes/850 events; independent processes write/read 1000/1000 paired parity to Python, 820 exact/2 wrong/178 refused, 822 internal checks, 820 gold support matches. Snapshot 14/14 (7 malformed rejected), restart revision 6/6, canonical cmp and UBSan PASS. Read RSS 4964 KiB. Bounded logical persistence, no fsync/crash/concurrency guarantees; full core and fresh independent validation NOT RUN. Multi-fact reasoning next; mass NO-GO.

BABI-multifact (R09/R10): [отчёт](../experiments/BABI-multifact/README.md), new bAbI QA2 test, train-informed manual grounding and native two-fact temporal replay with independent backward evidence verification. 4398 facts, 1000/1000 answers and gold support sets exact, Python baseline paired parity, 12 controls and UBSan PASS. Native query+verification p50/p95/p99 5410/11300/25061 ns, RSS 4172 KiB. No general learned reasoning, conflict test, transfer snapshot or COGS integration; longer chains and independent validation next. Mass NO-GO.

P01 prototype/v0.1: [отчёт](../prototype/v0.1/README.md), #69. CLI uses existing R10.3/4 + R07.1: 840/840 regression, 12 controls, UBSan PASS; 688 direct, 52 derived, 100 unknown. Scope limited; P02 ready language component next. No independent or LLM comparison. Mass NO-GO.

P02 (first integration): [report](../prototype/v0.1/language/README.md), ready spaCy 3.8.21/en_core_web_sm 3.8.0, 421/452 Wikidata labels, native IPC. Known-projection generated 368/648 exact, 280 refused, 0 wrong; 6 unsupported controls correct; 92 of 740 underlying relations excluded for missing/nonunique labels. Warm pipeline p50/p95/p99 2.36/3.63/4.20 ms including refusals; Python RSS 160688 KiB, venv 242 MiB, total RSS not measured. Partial P02, no independent natural QA or baseline comparison; P03 bounded knowledge expansion and representative end-to-end evaluation next. Mass NO-GO.

V2-01/02: [architecture](ARCHITECTURE-V2.md), [protocol](V2-EVALUATION.md), [CPU A/B pilot](../prototype/v2/baseline/README.md), #72. A 0/4 B 1/4 exact, fresh processes median 3.025/11.346s, RSS 2214092/2261884 KiB. Not strong baseline, no II comparison; partial V2-02, mass NO-GO.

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

V2-04 learned decomposition skeletons: [report](../prototype/v2/decomposition/README.md), #72. BREAK QDMR-high-level 15784 fit/1719 calibration/3130 official dev. Majority/centroid/learned exact operator+dependency skeleton 833/1270/2025; margin1 frozen selective 1460/1840 accepted, 1290 refusals, 380 wrong. One normalized train/dev overlap excluded diagnostic 2024/3129 unfiltered. 20230 native/Python plan schedules, 48881 nodes, 10+5 controls, UBSan, full source-to-evaluation reproduction PASS. No literal operands, operation execution, answer or full QDMR metric, no default runtime promotion. Next ground intermediate arguments/relations and execute checked steps. V2-07 external comparisons NOT RUN, mass NO-GO.

V2-04 content anchors + typed execution: [report](../prototype/v2/grounded-plan/README.md), #72. BREAK 15705 fit valid/339966 token-node rows, reused 3130 dev: gold-skeleton anchor F1 .729480 vs all words .516899; predicted skeleton .684150, joint exact content sets+skeleton 201/3130. Typed executor separately 688 direct-pair +52 derived-pair real projection plans, 1000 synthetic computation,100 correct unknown refusals; 1534 witness checks,11 controls, UBSan, full feature/model/evaluation replay PASS. No automatic anchor-to-operand translation or raw QA execution. No default runtime change or external comparison; next role-specific operand binding and fresh end-to-end QA. Mass NO-GO.

V2-04 raw financial document -> checked arithmetic: [report](../prototype/v2/finqa/README.md), #72. FinQA 5670 fit/581 cal/883 official dev, 73916 operand rows, own 1 MiB weights. Raw pipeline one binary op, custom answer metric: 86 correct/441 candidates/883 total, 355 wrong, 442 refused, 82 exact programs. Gate FAIL; 437/475 supported gold operand pairs available, 282/441 identical selected values. 1407 native executions, 1424 independent source checks, 8 controls, full preparation/fit/eval parity and UBSan dev replay PASS. No official scorer, general BREAK binding, baseline comparison or production promotion. Next joint operand binding with relation/unit constraints, fresh evaluation. V2-07 NOT RUN, mass NO-GO.

V2-04 joint financial operand binding: [report](../prototype/v2/joint-finqa/README.md), #72. 2702 fit questions,46649 pair rows; calibration selects weight2 (88 vs36 correct), gate FAIL. Fresh FinQA official test 1147: independent→joint 94→186 correct, 85→180 exact ordered programs, 375→6 equal operand values, both 551 candidates. Nonoverlap 93→184/1139; 106 paired gains,14 losses. 4914 independent source/arithmetic checks,4826 native executions, full feature/fit/calibration reproduction and UBSan test parity PASS. Custom score, no official scorer or external comparison. No default promotion. Next multi-step references and typed unit/period grounding on fresh data. Mass NO-GO.

V2-04 register programs and exact rationals: [report](../prototype/v2/multistep/README.md), #72. Literature ELASTIC/DyRRen/PAL/PoT/APOLLO/FINDER/PathSymphony; compact learned typed program + step-conditioned binding + bounded search preferred, no universal best proven. 38 skeletons, 121363 binding rows. Reused FinQA calibration previous/greedy/beam 88/99/166 correct of581; fresh TAT-QA dev numeric subset 76/98/133 of718, beam 547 numeric candidates vs267 previous, precision falls 28.46→24.31%, nonnumeric not scored; no official evaluator. Native rational registers, 4228 selected program trace checks,2000 seeded scenarios,11 controls,UBSan parity, both weights refit byte-identical; full feature/eval rerun not done. No dynamic intermediate retrieval/semantic unit verification/default promotion, no external model comparison. Next step-conditioned evidence and adaptive verification/search with fresh evaluation. Mass NO-GO.
