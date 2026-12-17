# Дорожная карта II

Актуализация: 2026-12-15. Статусы относятся к исследовательским этапам, а не готовности универсального ИИ.

## Основной приоритет — II v2 (решение владельца 2026-12-15)
[Архитектура II v2](docs/ARCHITECTURE-V2.md) · [Протокол оценки](docs/V2-EVALUATION.md) · [Задача #72](https://github.com/Designersss/ii/issues/72). v0.1 сохраняется как эталон C, не ограничивает новую архитектуру. Единый обучаемый цикл, выборочное вычисление, компактная память, проверяемые навыки, модель мира. Предварительные цели CPU 4 GiB, >=3x скорость и >=2x меньше RAM против сильного B при сопоставимом качестве/покрытии. V2-01 согласовано; V2-02 частично: [первый локальный пилот](prototype/v2/baseline/README.md), Qwen3-1.7B Q4_K_M, 4 paired HotpotQA validation questions, A 0/4, B BM25 1/4, median cold-process 3.025/11.346 s, native RSS 2214092/2261884 KiB. НЕ полноценный сильный эталон, сравнение II NOT RUN. По решению владельца V2-02 полноценное сравнение отложено до готовности собственного прототипа; V2-03 в работе; mass education NO-GO.

| Этап II v2 | Статус |
|---|---|
| V2-01 Архитектура | Согласована и зафиксирована |
| V2-02 Сильные эталоны | CPU A/B пилот; сильный эталон отложен до сравнения |
| V2-03 Адаптивное ядро | Нативный цикл и первый обучаемый маршрутизатор PASS; выигрыша над эвристикой нет |
| V2-04 Обучаемый смысл | Рациональные регистры и многошаговый поиск; TAT-QA 133/718 числовых, надёжность и динамическое связывание открыты |
| V2-05 Приобретение навыков | Первый ограниченный синтез, проверка, версия и откат PASS |
| V2-06 Модель мира | Первые приобретённые переходы и планирование 120/120 synthetic PASS |
| V2-07 Независимая оценка | Сравнение моделей отложено, raw coverage gate не пройден |
| V2-08 Образование | NO-GO до ворот |
| V2-09 Публичная среда | NO-GO до ворот |

## Исторический приоритет v0.1

### II Prototype v0.1 (сохранён как эталон C)

Решение владельца: перейти от последовательной разработки элементарных учебных навыков к сборке целостного прототипа; использовать существующие открытые знания, синтаксические анализаторы и формальные алгоритмы как заменяемые инструменты, развивать собственное ядро памяти, обучения, мышления, метамышления, композиции навыков и проверки. Не строить оболочку LLM. COGS/SLOG/bAbI и исторические эксперименты остаются регрессиями, не отдельными целями оптимизации. Незакрытые R06–R10 не объявляются завершёнными.

| Этап | Результат |
|---|---|
| P01 | Первый запускаемый нативный CLI: импорт, snapshot, прямой поиск, классификационный вывод и проверяемые основания — ограниченная сборка PASS |
| P02 | Первый языковой адаптер подключён; покрытие ограничено, независимая оценка открыта |
| P03 | Контролируемый импорт нескольких лицензированных открытых источников; компактность, provenance, обновление |
| P04 | Целостный пользовательский цикл и независимые реальные задачи, в том числе многофактные; отказы/ошибки/покрытие |
| P05 | Сопоставимое сравнение с ChatGPT, Claude, DeepSeek и сильными специализированными эталонами, при наличии разрешённого доступа |

[Задача #69](https://github.com/Designersss/ii/issues/69) — основной приоритет. [P01: исходники, запуск и результаты](prototype/v0.1/README.md). 840/840 регрессионных запросов (688 прямых, 52 выводимых, 100 unknown), 12 controls, UBSan PASS. Полная интеграция и естественный язык не достигнуты. Массовое образование и публичная публикация только после измеримых ворот, прежнее NO-GO сохраняется.

## Историческая дорожная карта

| ID | Направление | Статус |
|---|---|---|
| R-01 | Философия и цели | Согласовано |
| R-02 | Общая архитектура | Согласовано |
| R-03 | Фундаментальная память | Числовые исследовательские прототипы проверены |
| R-03.1 | Адаптивное хранение | Эксперименты проведены |
| R-03.2 | Обнаружение закономерностей | Эксперименты проведены |
| R-03.3 | Составные навыки и перенос | Эксперименты проведены |
| R-03.4 | Ассоциативный поиск | Эксперименты проведены |
| R-03.5 | Выбор способа решения | Эксперименты проведены |
| R-03.6 | Объединение механизмов | Эксперименты проведены |
| R-03.6.1 | Нативная производительность | Эксперименты проведены |
| R-03.6.2 | Компактная память | Эксперименты проведены |
| R-03.6.3 | Синтез и исполнение навыков | Эксперименты проведены |
| R-03.6.4 | Единое нативное ядро | Эксперименты проведены; исторические архивы остаются вне GitHub |
| R-03.7 | Итоговая проверка масштабирования | Эксперименты проведены; ограничения зафиксированы |
| R-04 | Элементарные когнитивные операции: объекты, свойства, отношения, события, вывод | Исследовательская веха завершена |
| R-04.1 | Объекты и понятия | Эксперимент проведён |
| R-04.2 | Свойства объектов | Эксперимент проведён |
| R-04.3 | Отношения | Эксперимент проведён |
| R-04.4 | Действия и события | Эксперимент проведён |
| R-04.5 | Причинные связи | Эксперимент проведён |
| R-04.6 | Логический вывод | Эксперимент проведён |
| R-04.7 | Исключения и противоречия | Эксперимент проведён |
| R-04.8 | Объединение и проверка | Эксперимент проведён |
| R-05 | Универсальный механизм мышления | Исследовательская веха завершена; универсальность не доказана |
| R-05.1 | Минимальный цикл решения | Эксперимент проведён |
| R-05.2 | Выбор способа решения | Эксперименты проведены |
| R-05.2a | Калибровка выбора стратегии поиска | Эксперимент проведён |
| R-05.2b | Сопоставление извлечения, вычисления и вывода | Эксперимент проведён |
| R-05.3 | Композиция операций | Эксперимент проведён |
| R-05.4 | Интеграция числовых и семантических механизмов | Ограниченный эксперимент проведён |
| R-05.5 | Оценка качества и ресурсов | Локальная оценка проведена; внешняя независимая предстоит |
| R-06 | Самостоятельное обучение | В работе |
| R-06.1 | Протокол и наборы задач | Зафиксирован, генератор проверен |
| R-06.2 | Альтернативные гипотезы и выбор примеров | Эксперимент проведён |
| R-06.3 | Пополнение и пересмотр навыков | Эксперимент проведён |
| R-06.4 | Перенос и композиция навыков | Эксперимент проведён |
| R-06.5 | Оценка обобщения и ресурсов | Локальная оценка проведена, внешняя NOT RUN |
| R-06.6 | Первичное усвоение реальных структурированных знаний и компактность | В работе |
| R-06.6a | Малый пилот точной памяти Wikidata | Эксперимент проведён |
| R-06.6b | Масштабирование, обновления и происхождение | Ограниченный эксперимент проведён |
| R-06.6c | Нативные измерения, обновления, происхождение и вывод | Ограниченный эксперимент проведён |
| R-06.6d | Точечный пересмотр и проверяемые обоснования | Эксперимент проведён |
| R-06.6-native-full | Полный нативный прогон 76206 троек и интеграция компактного формата | Открыто: полные локальные данные недоступны |
| R-07 | Проверка, достоверность и актуализация | Локальные исследования завершены; ограничения открыты |
| R-07.1 | Модель достоверности, происхождения, конфликтов и актуальности | Эксперимент проведён |
| R-07.2 | Надёжность и независимость источников | Эксперимент проведён, строгий критерий не достигнут |
| R-07.3 | Вывод и пересмотр оснований | Эксперимент проведён |
| R-07.4 | Оценка качества и ресурсов | Локальная оценка проведена, внешний пилот ограничен |
| R-08 | Метамышление | Локальные исследования завершены; ограничения открыты |
| R-08.1 | Контракт задачи, методов и бюджета | Эксперимент проведён |
| R-08.2 | Измеримый выбор метода | Эксперимент проведён, адаптивное преимущество не доказано |
| R-08.3 | Пересмотр стратегии | Ограниченный эксперимент проведён |
| R-08.4 | Локальная и внешняя оценка | Локальная оценка и ограниченный ARC pilot проведены |
| R-09 | Понимание естественного языка | Исследовательская веха оценена; общее понимание не достигнуто |
| R-09.1 | Формальное представление смысла | Ограниченный эксперимент проведён |
| R-09.2 | Композиционный разбор и контекст | Ограниченный эксперимент проведён |
| R-09.3 | Формирование проверяемых ответов | Ограниченный эксперимент проведён |
| R-09.4 | Внешняя и локальная оценка | Эксперимент проведён; FOLIO coverage 0% |
| R-10 | Первичное образование интеллекта | Локальные пилоты оценены; образование не достигнуто; NO-GO |
| R-10.1 | Программа, протокол и генератор | Проверены |
| R-10.2 | Приобретение словаря и композиционных соответствий | Малый синтетический пилот PASS |
| R-10.3 | Приобретение структурированных знаний | Малый импорт PASS |
| R-10.4 | Удержание, перенос, применение и пересмотр | Локальный пилот PASS; COGS raw 0% |
| R-10.5 | Масштабирование по измеримым воротам | Оценка завершена; ворота не пройдены; массовое обучение NO-GO |

Дальнейшие цели: формализация математической модели и выбор технологий по результатам экспериментов, независимая оценка, образование в закрытой лаборатории, публикация read-only сервиса. Ранний план R-09–R-15 содержал эти пункты в ином порядке; позднее обсуждение изменило нумерацию R-09–R-10. Остальные номера не закреплены заново; цели не отменены.

Исторические архивы R-03.1–R-03.6.4 не переносим в GitHub (решение владельца от 2026-12-14, #1). Для R-03.7 используем доступный локальный прототип; новые исходники и отчёты фиксируем в GitHub. Если исторические файлы недоступны, явно отмечаем это и не выдаём новую реализацию за прежнюю.

## R-03.7 — критерии
- Воспроизводимая проверка текущего нативного ядра на нескольких размерах каталога.
- Проверить реальные неоднородные знания и именованные навыки отдельно от искусственных идентификаторов.
- Измерить задержки p50/p95/p99, RAM, размер файла, стоимость построения/открытия, корректность, локальное обновление; зафиксировать недоступные проверки.
- Не создавать аппаратный менеджер и не застревать в микрооптимизации; после проверки перейти к R-04.

Результаты R-03.7: [отчёт и тесты](experiments/R03-7/README.md). Переходим к R-04. Холодное чтение, конкурентность, масштабирование произвольных знаний и автоматическая инвалидизация зависимостей не проверены/не реализованы.

R-04.1: [формальный прототип объектов и понятий](experiments/R04-1/README.md); локальные тесты PASS. R-04.2: [типизированные свойства](experiments/R04-2/README.md), локальные тесты PASS; R-04.3: [отношения](experiments/R04-3/README.md), локальные тесты PASS; R-04.4: [действия и события](experiments/R04-4/README.md), локальные тесты PASS; R-04.5: [минимальная причинная модель](experiments/R04-5/README.md), локальные тесты PASS; R-04.6: [логический вывод](experiments/R04-6/README.md), локальные тесты PASS; R-04.7: [исключения и пересмотр](experiments/R04-7/README.md), локальные тесты PASS; R-04.8: [интеграционный эксперимент](experiments/R04-8/README.md), локальные тесты PASS; R-05 — следующий этап.

Стратегическая цель и критерии лидерства: [docs/EVALUATION.md](docs/EVALUATION.md). Обязательные ориентиры: ChatGPT, Claude и DeepSeek; внешние сравнения подключаются по мере готовности способностей и наличия согласованного доступа. R06.1 фиксирует протокол, R06.5 сравнивает освоенные способности; недоступные проверки отмечаются NOT RUN.

R-05.1: [минимальный цикл](experiments/R05-1/README.md), локальные тесты PASS; R-05.2 — следующий подэтап.

R-05.2a: [выбор стратегии поиска](experiments/R05-2a/README.md), локальные тесты PASS; преимущества над сильной простой стратегией не показаны. R-05.2b: [сопоставление способов](experiments/R05-2b/README.md), локальные тесты PASS; R-05.3: [композиция](experiments/R05-3/README.md), локальные тесты PASS; R-05.4: [ограниченная интеграция](experiments/R05-4/README.md), локальные тесты PASS; R-05.5: [оценка](experiments/R05-5/README.md), GO для дальнейшего исследования, NO-GO для заявления об универсальности; R-06 — следующий этап.

R-06.1: [протокол и генератор](experiments/R06-1/README.md), локальные проверки генератора PASS, алгоритм обучения не изменён; R-06.2 — следующий подэтап.

R-06.6 согласован владельцем: ограниченный пилот Wikidata, компактное точное хранение и применение знаний, измерения качества и ресурсов. R-10: потоковое образование на проверенных корпусах с ростом объёма до 20–100 млрд входных токенов при прохождении ворот. Масштаб — цель, а не гарантия сжатия.

R-06.2: [активный выбор](experiments/R06-2/README.md), локальные проверки PASS, +25/3072 правильных прогнозов против пассивного режима, высокая цена выбора; R-06.3 — следующий подэтап.

R-06.3: [пополнение и пересмотр](experiments/R06-3/README.md), локальные проверки PASS; 2981/3072 правильных прогнозов на development seed; R-06.4 — следующий подэтап.

R-06.4: [перенос навыков](experiments/R06-4/README.md), локальные проверки PASS, преимущество над ограниченной грамматикой cold, не над handcrafted; общие ссылки уменьшают JSON против дублирования. Следующий R-06.5.

R-06.5: [контрольная оценка](experiments/R06-5/README.md), 3020/3072 правильных прогнозов expand, 52 отказа, 0 неверных чисел. Перенос не улучшил результат; внешние модели NOT RUN, сравнение остаётся открытым. Следующий R-06.6.

R-06.6a: [первый пилот реальных знаний](experiments/R06-6a/README.md), 699 троек, точное восстановление; компактный индекс 6252 против 8876 байт Fixed, gzip 3699 байт. R-06.6b — следующий подэтап; внешняя оценка остаётся открытой.

R-06.6b: [масштабирование точной памяти](experiments/R06-6b/README.md), 76206 уникальных троек, Block32 419057 байт против Fixed 991424; Block32 медленнее. R-06.6c — нативные измерения, gzip, обновления, происхождение/конфликты и вывод; R06.6 остаётся открытым.

R-06.6c: [нативные измерения и вывод](experiments/R06-6c/README.md), 699 реальных и 89472 синтетических троек C++; 76206 реальных троек — вывод отдельно в V8, 55972/55972, 448 синтетических контролей свидетельств. Полный нативный реальный прогон и постоянное точечное изменение остаются открытыми.

R-06.6d: [пересмотр и обоснования](experiments/R06-6d/README.md), 688 реальных P31/P279, 408608 начальных и 78440 сравнений после правок, 52 устаревших доказательства отклонены, 105 записей журнала 2784 B, UBSan PASS. R06.6-native-full остаётся открытым (не повторять попытки доступа без новых условий); далее R07.1 параллельно с незакрытой внешней оценкой и полной нативной проверкой.

Решение владельца 2026-12-14: расширить образовательные источники за пределы Wikidata и подключать опубликованные научные бенчмарки по мере готовности способностей. [Реестр и методика](docs/PUBLIC-DATA-AND-BENCHMARKS.md). R07: ProofWriter/FEVER, формальные адаптации отдельно от исходного текста; R08: ARC-AGI-2 при готовности представления сеток; R09/R10: языковые, фактологические и комплексные тесты. Собственные тесты сохраняются для регрессий, не заменяют внешнюю оценку. R06.6-native-full и R06.5ext открыты.

R-07.1: [временная модель свидетельств](experiments/R07-1/README.md), 49152 запросов и 25888 проверок ID PASS, C++20/UBSan PASS, синтетические данные. R-07.2 — следующий подэтап, внешние научные бенчмарки NOT RUN.

R-07.2: [надёжность источников](experiments/R07-2/README.md), внешний Population 293 объекта, heldout weighted 53/59 против raw 44/59 без порога, строгая политика отказалась от всех; известные копии инвариантны, при смене качества риск вырос. FEVER/ProofWriter NOT RUN. Следующий R07.3.

R-07.3: [временный вывод](experiments/R07-3/README.md), 81920 сравнений состояний и 20684 проверок доказательств PASS, 1064 старых DAG отклонены при изменении времени. Ациклические signed правила, C++20/UBSan PASS, синтетика. R07.4 следующий; внешние бенчмарки NOT RUN.

R-07.4: [сравнительная оценка](experiments/R07-4/README.md), 192000 synthetic states и 9982 proof checks PASS. FOLIO v0.0 validation: 5/204 supported, II 3/5 (3/204), classical 5/5. Внешние LLM/ProofWriter/FEVER NOT RUN, критерий R07.2 и расширение логики открыты. R08 — следующее направление.

R-08.1: [контракт методов](experiments/R08-1/README.md), 12288 проверок матрицы, 6534 числовых и 28 ручных PASS. C++20/UBSan, фиксированный диспетчер, не адаптивный выбор. R08.2 следующий.

R-08.2: [выбор метода](experiments/R08-2/README.md), 18000 сравнений и 6 контролей PASS, сокращённый перебор classical tight 732 vs 223 корректных статусов из 1800; full batch 4.341 vs 15.213 ms, динамический выбор 5.379 ms. Предпочтителен простой метод, R08.3 следующий.

R-08.3: [пересмотр стратегии](experiments/R08-3/README.md), 9000 синтетических задач, 27000 сравнений и 11 контролей PASS. Exact 1883/2231/2298 (без пересмотра/пересмотр/план), 0 wrong. Предварительный план лучше по покрытию и затратам относительно пересмотра. Отдельный прототип, интеграция NOT RUN. R08.4 следующий.

R-08.4: [итоговая оценка](experiments/R08-4/README.md), 36000 сравнений PASS, при достаточном бюджете план и пересмотр 6000/6000 exact, план 4.107 vs 5.078 ms; ARC-AGI-2 0/24, 96 NOT RUN. Интеграция, расширение ARC и внешние сравнения открыты. Далее R09.

R-09.1: [семантический интерфейс](experiments/R09-1/README.md), 6000 синтетических фраз, basic 2018/6000 vs extended 6000/6000, 0 wrong frame, 17 отказных и 4 положительных контроля PASS. C++20/UBSan, фиксированная английская грамматика, не общее понимание. R09.2 следующий.

R-09.2: [композиция и контекст](experiments/R09-2/README.md), 6000 синтетических документов x3 режима, 1500/3000/6000 exact, 0 wrong, 22 ручных контроля PASS, C++20/UBSan PASS. Ограниченная грамматика, COGS/SLOG NOT RUN, интеграция открыта. Далее R09.3.

R-09.3: [проверяемые ответы](experiments/R09-3/README.md), 6000/6000 exact states, direct baseline 5950/6000, 2054 verified proofs, 37 выводов без прямого свидетельства, 16 controls, UBSan PASS. Ограниченная интеграция R09/R07, внешние наборы NOT RUN. Далее R09.4.

R-09.4: [итоговая оценка](experiments/R09-4/README.md), 8192/8192 новых синтетических запросов, 4140 verified proofs, 8192 rendered checks, 12 controls, UBSan PASS; исходный FOLIO v0.0 validation 0/1292 предложений разобраны, 0/204 задач прошли grounding gate, end-to-end NOT RUN. R09 исследовательская веха завершена, языковая способность не достигнута. R10 следующий: малый контролируемый пилот и ворота качества; массовый текстовый корпус пока NO-GO.

R-10.1: [протокол образования](experiments/R10-1/README.md), генератор/scorer, 960 train / 336 dev / 336 test, 40/13/13 непересекающихся пар, 7 scorer controls PASS, deterministic PASS; COGS pinned source доступен. Learner NOT RUN. R10.2 следующий (#49), масштабирование только после измеримых ворот.

R-10.2: [пилот](experiments/R10-2/README.md), 312/312 dev и test, 24/24 unknown отказа, 0 wrong, 960/960 train, 9 controls PASS. 421 vs 32646 bytes state; RSS ~16 MiB, batch slower vs lookup. Fixed grammar, supervised, COGS/LLM NOT RUN. R10.3 next; mass NO-GO.

R-10.3: [импорт](experiments/R10-3/README.md), 688/688 исходных троек, 4128 запросов, 1376 оснований, 144 синтетических временных запроса, 9 отклонений без частичной замены, 12 контролей и UBSan PASS. Provenance файловый, даты условны; полный snapshot и интеграция NOT RUN. R10.4 next, mass NO-GO.

R-10.4: [удержание](experiments/R10-4/README.md), 688 старых/64 искусственных новых троек, 9216 запросов и 4224 основания на проход до/после reload, 43602 B snapshot, 5 malformed controls, UBSan PASS. 12 aliases, old/alias each 312/312, cold 0/312, 24/24 unknown refused. COGS dev raw acceptance 0/3000, official score NOT RUN. R10.5 gate assessment next; mass NO-GO.

R-10.5: [оценка ворот](experiments/R10-5/README.md), 1k/10k/100k synthetic triples, 60000 query checks and 222000 evidence identity checks PASS, UBSan 1k PASS. At 100k snapshot 7477860 B/gzip 1010775 B, read RSS 28940 KiB, p50/p99 1470/3540 ns. Capacity only. FOLIO/COGS raw coverage 0%; интеграция и внешний score NOT RUN. NO-GO массового образования; #49 остаётся открытой. Следующее исследование в R09/R10: малый supervised semantic grounding на COGS train, раздельная оценка dev/test/gen, затем интеграция и повторная оценка ворот. Не присваиваем новый номер без согласования.

COGS-pilot (R09/R10): [отчёт](experiments/COGS-pilot/README.md), pinned generated English train 24155, strict LF exact dev/test/gen 2599/3000, 2603/3000, 8958/21000; wrong 2/2/57, refused 399/395/11985. 668 bindings/1416 patterns; 437917 B vs memo 3905735 B. Structural categories 0/3000, primitive transfer gaps, role errors. GO limited follow-up on lexical primitives, verb roles and composition, not mass education. Grounding and integration, official scorer and stronger baselines NOT RUN. No new roadmap number.

COGS-composition (R09/R10): [отчёт](experiments/COGS-composition/README.md), 63 new bindings from 143 primitive rows, nominal PP composition. Primitive-only gen 13211/21000, composition gen 15383/21000 vs prior 8958/21000; dev/test 2654/3000, 2659/3000; wrong 2/2/58, refused 344/339/5559. Structural categories 756/968/0 of 1000 each. State 456533 B (+4.25%). Comparative public regression, hand-designed compositional prior, not independent language validation. Next CP recursion, verb-role disambiguation and independent evaluation, then grounding/integration. Mass NO-GO.

COGS-clauses (R09/R10): [отчёт](experiments/COGS-clauses/README.md), learned 40 prefix bindings and single-role evidence for 84 lemmas. Clausal composition dev/test/gen exact 2683/3000, 2687/3000, 16227/21000, wrong 2/2/58, refused 315/311/4715. CP recursion 629/1000, PP recursion 985/1000, subject PP 756/1000. Guard gen 15018 exact/22 wrong/5960 refused; over-refusal, not default. State 459354 B. Six controls and py_compile PASS. Public comparative evaluation, restricted grammar; next ambiguity-aware role evidence, independent evaluation and integration. Mass NO-GO.

COGS-roles (R09/R10): [отчёт](experiments/COGS-roles/README.md), train-only lexical role candidate resolution; dev/test/gen exact 2781/3000, 2789/3000, 17458/21000, wrong 2/2/58, refused 217/209/3484. Gen +1231 exact, state 468630 B, six controls and py_compile PASS. Comparative public regression, independent evaluation and grounding/integration NOT RUN. Mass NO-GO.

COGS-role-consistency (R09/R10): [отчёт](experiments/COGS-role-consistency/README.md), post-hoc exploratory consistency check; repair dev/test/gen exact 2783/3000, 2791/3000, 17505/21000, wrong 0/0/11, refused 217/209/3484. Paired gen 47 wrong→exact, no prior exact changed. State unchanged 468630 B, +23% gen batch time; nine controls PASS. Independent evaluation and integration NOT RUN; mass NO-GO.

SLOG-transfer (R09/R10): [отчёт](experiments/SLOG-transfer/README.md), frozen COGS-trained zero-shot SLOG COGS-LF test/gen repair exact 2699/4046 (66.71%), 4677/17000 (27.51%), wrong 3/80, refused 1344/12243. Zero exact normalized sentence overlap with COGS train; related benchmark, not independent design. Three paired repairs, no previously exact changes; 11/17 structural categories 0 coverage. State 468630 B. Official scorer, role-shift challenge, strong external baseline and integration NOT RUN. Structural syntax next; mass NO-GO.

SLOG-relative (R09/R10): [отчёт](experiments/SLOG-relative/README.md), hand-designed recursive object-gap relative fallback. SLOG test/gen strict exact 2947/4046, 7436/17000, wrong 3/80, refused 1096/9484; paired +248/+2759 exact, no previously accepted changes. Center embedding 2000/2000 gen, COGS gen unchanged 17505/21000. All 80 strict SLOG gen mismatches case-only; strict score retained. Seven controls PASS, state 468630 B unchanged (not total runtime footprint). Public regression, independent evaluation and integration NOT RUN; questions/other gaps next, mass NO-GO.

SLOG-questions (R09/R10): [отчёт](experiments/SLOG-questions/README.md), hand-designed wh-gap binding via declarative reconstruction. SLOG test/gen strict exact 3237/4046, 12187/17000 (71.69%), wrong 3/85, refused 806/4728. Paired +290/+4751 exact, five new case-only mismatches, no prior accepted changes. COGS gen unchanged 17505/21000. Six controls PASS, learned state 468630 B unchanged. Public regression, independent evaluation and knowledge query execution NOT RUN; mass NO-GO.

SLOG-relative-gaps (R09/R10): [отчёт](experiments/SLOG-relative-gaps/README.md), bounded subject/recipient relative-gap reconstruction. SLOG test/gen strict exact 3451/4046, 13642/17000 (80.25%), wrong 4/109, refused 591/3249. Paired +214/+1455 exact, +1/+24 wrong (new gen errors differ in atom content, boundary ambiguity), no previous accepted changes. COGS gen unchanged 17505/21000. Six controls PASS, learned state 468630 B unchanged. Experimental variant only; independent evaluation and integration NOT RUN; mass NO-GO.

SLOG-boundaries (R09/R10): [отчёт](experiments/SLOG-boundaries/README.md), восстановление одноаргументных конструкций по train evidence и проверка наблюдавшихся ролей. Frames: SLOG test/gen strict exact 3547/4046, 13890/17000 (81.71%), wrong 4/90, refused 495/3020. Gen +248 exact, -19 wrong net, 4 new wrong; 85 case-only mismatches, 5 non-case; no prior exact changes. COGS gen unchanged 17505/21000. Six controls PASS, learned state 468630 B unchanged. Public regression, independent evaluation and integration NOT RUN; mass NO-GO.

BABI-event-memory (R09/R10): [отчёт](experiments/BABI-event-memory/README.md), standalone event memory and query binding on fresh bAbI v1.2 QA5 test. Frozen raw parser 0/1000; train-vocabulary adapted and direct baseline both 820 exact/2 wrong/178 refused, 820 support ID matches. Ten controls PASS; state 468823 B, not full memory footprint. External synthetic QA, not zero-shot adapted, no advantage over simple baseline; native integration, persistence and independent role-shift challenge NOT RUN. Mass NO-GO.

BABI-native-memory (R09/R10): [отчёт](experiments/BABI-native-memory/README.md), Python language adapter → unchanged native R04.1/R04.4/R07.1 components. QA5 regression 1000/1000 paired identical to Python, 820 exact/2 wrong/178 refused, 822 internal checks, 820 support matches. Historical/withdrawal/scope controls 12/12, UBSan PASS. Native query+verification p50/p95/p99 1030/2340/3130 ns, RSS 4060 KiB, separate adapter 0.46 s batch/34016 KiB. Not end-to-end latency; durable memory, full core and independent validation NOT RUN. Mass NO-GO.

BABI-persistent-memory (R09/R10): [отчёт](experiments/BABI-persistent-memory/README.md), canonical native event snapshot 29091 B, 200 scopes/850 events; independent processes write/read 1000/1000 paired parity to Python, 820 exact/2 wrong/178 refused, 822 internal checks, 820 gold support matches. Snapshot 14/14 (7 malformed rejected), restart revision 6/6, canonical cmp and UBSan PASS. Read RSS 4964 KiB. Bounded logical persistence, no fsync/crash/concurrency guarantees; full core and fresh independent validation NOT RUN. Multi-fact reasoning next; mass NO-GO.

BABI-multifact (R09/R10): [отчёт](experiments/BABI-multifact/README.md), new bAbI QA2 test, train-informed manual grounding and native two-fact temporal replay with independent backward evidence verification. 4398 facts, 1000/1000 answers and gold support sets exact, Python baseline paired parity, 12 controls and UBSan PASS. Native query+verification p50/p95/p99 5410/11300/25061 ns, RSS 4172 KiB. No general learned reasoning, conflict test, transfer snapshot or COGS integration; longer chains and independent validation next. Mass NO-GO.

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

V2-04 bounded independent-branch delegation: [report](prototype/v2/agents/README.md), #72. Reconstructed isolated Python lab dispatcher with bounded process pool; frozen #88 unchanged. Reused TAT-QA first 200 questions, 1112 ordered candidate programs exact parity in all modes; native/UBSan traces identical, 4 controls PASS. Median serial/eligible-parallel/adaptive 2.698/1.929/2.097 s (3 runs, two workers), 1.40x coarse parallel speedup, adaptive threshold worse than all eligible here. No fresh quality, full resources, native agent or default promotion. Next intermediate semantic grounding/verification and fresh evaluation; V2-07 NOT RUN, mass NO-GO.

V2-04 intermediate register evidence and process verifier: [report](prototype/v2/stepcheck/README.md), #72. 388 fit/193 reused FinQA calibration questions, 3193 step proxy labels, 1757 cal steps. Balanced AUC .67837, TP114/FP765, alpha0/no gate; no promotion. Fresh disjoint TAT-QA train diagnostic 400 rows each: initial numeric 23/155, balanced 24/173 (oracle58/173). Balanced 6184 candidate executions,12346 source checks,7684 intermediate register checks,10 controls, external UBSan trace parity, full balanced replay reproducible. Sparse explicit unit/period metadata, no dynamic retrieval, official scorer or external-model comparison. Next intermediate-state-conditioned evidence retrieval and richer relation binding; mass NO-GO.

V2-04 register-conditioned dynamic evidence retrieval: [report](prototype/v2/dynamic-evidence/README.md), #72. Sequential beam binds new operands after exact register execution, dynamic uses prior source ancestry. Reused FinQA150 frozen/static/dynamic correct45/44/44; fresh TAT-QA200 (84 numeric) 12/12/12, oracle28 each. Zero raw selected register-conditioned programs; gold-shape diagnostic57 static/dynamic14/15 correct, oracle23/22, more pair scores. 7596 candidate executions,16063 source checks,10633 register comparisons,4 controls, external dynamic UBSan parity, raw replay and frozen checksums PASS. No default promotion or external comparison. Next learned composition and relation binding with late-operand supervision; mass NO-GO.

V2-04 grammar-constrained compositional register planner: [report](prototype/v2/compositional/README.md), #72. Native-trained factorized operation/argument heads, revised separate length head, no complete plan bank at decoder. Own same-fit bank/compositional calibration581 top1 341/345 initial,342/347 revised; top3 378/424,379/415. Structural holdouts197/321: zero top1, revised one top3, eight novel but wrong top1. 7997 synthetic-bound native plan checks,5 grammar controls each,UBSan parity, full revised replay PASS. No reliable unseen composition, real operand binding, default promotion or external comparison. Next semantic relation supervision and integrated capability assessment; mass NO-GO.

V2-04–06 unified research cycle: [report](prototype/v2/cycle/README.md), #72. Single JSONL controller integrates native memory/skills/world, gated word research and report planning/delegation/verification with optional dynamic and compositional alternatives. Native286/286 parity,268 correct; GSM/SVAMP2319/2319 parity,48/1319 and31/1000 exact. Fresh TAT-QA100 (49 numeric) 6 correct,39 candidates; frozen/dynamic/composed oracle11/13/12, union18 (not achieved). 1984 executions,4031 source checks,2429 register comparisons,100 serial/UBSan and frozen predictor parity,13 controls, repeat PASS. Payload18004158 B excluding runtime/libs; full eval31.70s, max single-process RSS282612 KiB not aggregate. Python research controller, no new semantic learning/global writes/default promotion. Next independent capability assessment and explicit semantic relation supervision; mass NO-GO, V2-07 NOT RUN.

V2-04–06 new-family assessment: [report](prototype/v2/assessment/README.md), #72. Frozen #93, manifest500 (ASDiv200, BoolQ100, DROP200). Normal0/500 all refused; research/explore correct7/200,6/100,5/200; 15 ASDiv unscored; selected parity500/500, exploration replay500/500. BoolQ always-true70/100, 9 valid boolean outputs. Oracle union BoolQ29/DROP31 vs frozen20/27, no actual gain. Sampled tree peak RSS/PSS explore167900/77181 KiB, wall26.712s incl extra timing, repeat27.345s. No official full scores or external-model comparison. Next learned passage entailment and typed semantic answer routing with fresh calibration/holdout; no additional search optimization before grounding; mass NO-GO.

V2-04 textual entailment and typed boolean reader: [report](prototype/v2/entailment/README.md), #72. Own native-trained sparse relation heads, SNLI30k fit/1200 dev hypothesis-only688 vs pair811; BoolQ8234 fit/1193 cal/fresh600 holdout majority369/question364/pair381/transfer378. Pair gate209/279=74.91%, below75%; no robust paired gain or transfer benefit. Reader explicit task, local spans, research candidates only. Full replay weights/metrics PASS,1800 adapter parity,8 controls. Pair NLI+Bool weights655360 B, reader loaded917504 B; resident Bool p50 .224ms, not full-system. No #80 role integration/default promotion/external comparison. Next compact learned interaction encoder and predicate alignment on separated data; mass NO-GO.

V2-04 compact context/token interaction encoder: [report](prototype/v2/token-encoder/README.md), #72. Own 24d embeddings/local context/bidirectional soft alignment, NumPy explicit gradients/Adam, same #95 fit/cal. Fresh SNLI1200 sparse/neural/blend845/779/857; fresh BoolQ600 sparse/direct-early/blend395/397/397, final overfit and transfer weak. Gated SNLI sparse673/829 vs blend718/906; BoolQ229/300 vs211/271. Both blends pass pilot75% but no robust paired gain/quality-matched advantage. 7 gradient+1 padding controls, full final training replay and evaluation parity PASS. Neural payload803340/803144 B, no default promotion. Next explicit predicate/argument alignment and typed routing; V2-07 NOT RUN, mass NO-GO.

V2-04 role alignment: [report](prototype/v2/role-alignment/README.md), #72. SNLI regression sparse/context 845/857 of 1200, learned role blends select zero. HANS sample 322/600 to 366 with syntax veto or 354 with predicted roles. One true entailment flagged per detector on SNLI. Eight separate sale controls pass. No promotion. Next validate uncertainty and routing independently. V2-07 NOT RUN, mass NO-GO.

V2-04 selective expert routing: [report](prototype/v2/selective-routing/README.md), #72. Fresh premise-disjoint SNLI1200/HANS2400 within known families. SNLI calibrated sparse/context/router correct 660/830,729/932,747/977 accepted; router 370 context calls vs1200, no parse selected. At 900 accepted post-hoc 702/709/705 correct. HANS reject-all (no eligible policy); forced veto 1409/2400, swap84/84, general reliability weak. Resident SNLI p50 .208 vs .506ms at differing coverage. Six controls, scalar parity and original metric/digest replay PASS. No default. Next independent uncertainty and grounded event composition; V2-07 NOT RUN, mass NO-GO.

V2-04 temporal event order: [report](prototype/v2/event-order/README.md), #72. TORQUE dev849 and fresh unused-train885 doc-disjoint questions (before/after subset). Strict span F1 dev/fresh: lexical22.56/24.97%, graph23.41/25.49%, always-empty21.67/24.75%; fresh paired interval crosses zero; empty baseline wins EM. Balanced resampling no robust gain. Graph reachable23/32 questions, zero multi-hop in slices; six raw chain controls + seven base controls PASS, all four weight replays, metric/digest parity and full balanced replay PASS. No default. Next direct event relation supervision; V2-07 NOT RUN, mass NO-GO.

V2-04 supervised temporal relations: [report](prototype/v2/temporal-relations/README.md), #72. MATRES original license unresolved; no MATRES rows used in training/evaluation. TRACIE IID (Apache-2.0 repository) 465/122 fit/cal contrast pairs, 2124 official-test pairs from 342 unseen stories. Majority 1362, lexical1324, context1418 correct; context gated432 correct/92 wrong/1600 refused, 82.44% precision, 24.67% coverage; starts603/962 ungated. Context-minus-lexical +4.43 points, story bootstrap [2.55,6.21]; swapped story1270/2124. No default, no full MATRES or V2-07; next contextual temporal grounding with external licensed four-way data; mass NO-GO.
