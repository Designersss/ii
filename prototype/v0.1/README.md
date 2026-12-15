# II Prototype v0.1 — P01 foundation

Решение владельца 2026-12-15, #69: перейти от изолированных учебных экспериментов к единой системе, переиспользовать готовые знания и открытые инструменты. Не строить оболочку LLM. COGS/SLOG/bAbI остаются регрессиями, не основным направлением оптимизации.

## Что запущено
Нативный CLI объединяет существующие R10.3/R10.4 Store и R07.1 evidence без изменения их исходников. При сборке исключены только прежние экспериментальные main. Импорт закреплённой проекции R06.6d, сохранение снимка и загрузка в отдельном процессе. Запросы к P31/P279: прямой ответ либо ограниченный BFS по иерархии P279 после первого отношения; проверка положительных и отрицательных свидетельств, пути и времени. Семантика: [Wikidata basic membership properties](https://www.wikidata.org/wiki/Help:Basic_membership_properties). P31 не транзитивно; P279 транзитивно. Проекция без квалификаторов; вывод относится к принятой проекции, не гарантии истинности реального мира. При конфликте целевого утверждения возвращается conflict, конфликтные посылки не используются. Unknown не означает false; budget отдельно. Проверка положительного пути не доказывает полноту поиска или универсальность. Начальная ошибка сборки из-за совпадения имени controls исправлена до freeze.

## Запуск
Из корня репозитория:
```sh
bash prototype/v0.1/build.sh /tmp/ii-v01
/tmp/ii-v01 import experiments/R06-6d/projection.tsv /tmp/ii-v01.snapshot
/tmp/ii-v01 query /tmp/ii-v01.snapshot
```
Команды: stats, exit, ask PROPERTY SUBJECT OBJECT SCOPE VALID ASOF BUDGET. Числовые Wikidata ID без Q/P; scope 1, valid 0, asof 1 для импортированной проекции. Для примера взять первые три колонки первой строки projection.tsv и передать в ask с 1 0 1 10000. Ответ: status, method, доказательные тройки и идентификаторы/локаторы источников. Query режим только читает снимок; импорт отдельной лабораторной командой. Это не граница публичной безопасности. Снимок прежнего ограниченного формата, не crash-safe или production база.

## Проверка
bash prototype/v0.1/run.sh. Заморожены исходники, зависимости и ранее использованная реальная проекция. Python независимый DFS oracle для той же положительной проекции, C++ BFS и проверка пути. 688 прямых отношений, 52 выводимых отношения, 100 синтетических неизвестных запросов, 840/840 совпадений; 12 ручных контролей (включая цикл, запрет P31 chaining, scope, asof, budget, conflict и withdrawal), UBSan PASS. Это интеграционная регрессия, не новый независимый набор, не сравнение с LLM. Seed не нужен. VPS GCC 15.2.0, Python 3.14.4, оборудование не перемерялось. Снимок 39016 B, бинарник 126248 B; import RSS 4348 KiB, regression wrapper RSS 13964 KiB, 0.04 s включает Python oracle, запуск и I/O. Не end-to-end latency. Исходная проекция уже в репозитории; новые данные не загружены.

## Следующая работа
P02: готовый CPU-языковой анализ (кандидаты spaCy small pipeline / Stanza, Universal Dependencies), подключить через заменяемый адаптер, проверять grounding и не выдавать синтаксис за смысл; не писать новую грамматику. Затем P03: контролируемый импорт нескольких открытых источников, P04: полный пользовательский цикл и независимые задачи, P05: сопоставимые сравнения с ChatGPT/Claude/DeepSeek. Не заявлять произвольный естественный язык, полноценное обучение, метамышление, единую полную память или лидерство. Исторический R03.6.4 остаётся вне GitHub; отсутствующие интеграции не скрывать. Mass NO-GO, публичный сервис пока не разворачивать.

P02 (first integration): [report](language/README.md), ready spaCy 3.8.21/en_core_web_sm 3.8.0, 421/452 Wikidata labels, native IPC. Known-projection generated 368/648 exact, 280 refused, 0 wrong; 6 unsupported controls correct; 92 of 740 underlying relations excluded for missing/nonunique labels. Warm pipeline p50/p95/p99 2.36/3.63/4.20 ms including refusals; Python RSS 160688 KiB, venv 242 MiB, total RSS not measured. Partial P02, no independent natural QA or baseline comparison; P03 bounded knowledge expansion and representative end-to-end evaluation next. Mass NO-GO.
