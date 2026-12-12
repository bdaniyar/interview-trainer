# Инвентарь обучения и среды

Состав курса включает весь AI9 и AI10.1–AI10.3 из R5. В поурочном инвентаре есть стабильные ID, slug и путь к исходному комплекту или записи плана. [Инвентарь TSV](content-quality/LESSON_INVENTORY.tsv) · [Редакторский аудит R4](content-quality/LEARNING_AUDIT.md) · [Проверки первого среза R5](AI_R5_FOUNDATIONS_VERIFICATION.md)

| Трек | Опубликовано | Запланировано | Архивные комплекты |
| --- | ---: | ---: | ---: |
| Backend | 370 | 36 | 11 |
| AI Engineering | 68 | 4 | 0 |
| Всего | 438 | 40 | 11 |

Реквизит практики в TSV берётся из манифеста AI и метаданных Python-задач. Привязки SQL и отдельные локальные лабораторные описаны в их реестрах и руководствах.

## Среда и материалы

| Часть | Где хранится и как выполняется |
| --- | --- |
| Урок | `content/<module>/<lesson>/lesson.md` в React-reader с Learn и Review. |
| Данные урока и интервью | `metadata.json` и `interview.json`. Lesson slug связывает сохранённый код с уроком, позиция вопроса участвует в его идентификаторе. |
| Python | Monaco, xterm.js, starter и эталон. FastAPI передаёт запуск Python 3.12 Runner, который создаёт отдельный контейнер. Check выполняет pytest с учебными данными. |
| SQL | 23 урока с PostgreSQL 17, Monaco SQL, Explorer, Run, Reset и Check на независимых наборах. [Руководство SQL Workspace](SQL_WORKSPACE.md) |
| Транзакции и индексы | Отдельные наборы PostgreSQL-сценариев, результаты планов и транзакций. [Transaction Lab](../transaction_lab/README.md) · [Index Lab](../index_lab/README.md) |
| Учебное состояние | FastAPI и SQLite для прогресса, XP, файлов и ответов. Часть настроек отображения и черновики SQL хранятся в браузере. |
| Дополнительная практика | 40 предсказаний Python, 50 SQL-записей, 12 сценариев тестирования, 15 операций, 59 отладочных и 20 архитектурных сценариев. Есть 20 наборов интервью. [Банки практики](../content/practice_banks.json) · [Наборы интервью](../content/interview_sets.json) |

## Проекты и лабораторные

| Проект | Где открыть |
| --- | --- |
| P1 LLM Chat API | [Контракт чата и потока](../projects/chat_api/README.md) |
| P2 Structured Trip Extraction | [Структурированные ответы и проверка качества](../projects/trip_extraction/README.md) |
| P3 Controlled Booking Assistant | [Инструменты и авторизация чтения](../projects/booking_assistant/README.md) |
| P4 PostgreSQL Vector Search | [Exact и HNSW](../projects/vector_search/README.md) |
| P5 Document Knowledge Assistant | [Retrieval, RAG и оценка](../projects/document_rag/README.md) |
| P6 LangChain Refactoring Comparison | [Прямой SDK и вариант с LangChain](../projects/langchain_comparison/README.md) |
| P7 Multi-tool Assistant with MCP | [Инструменты, transport и подтверждение](../projects/multi_tool_assistant/README.md) |
| P8 Durable LangGraph Workflow | [Подтверждение и восстановление после потери ответа](../projects/durable_langgraph_workflow/FINAL_INCIDENT.md) |
| P9 Study Materials AI Backend | [План проекта](AI_CURRICULUM_PLAN.md#p9--study-materials-ai-backend--после-ai10--2840-часов) |
| Architecture Lab | [Модульный монолит и отдельные сервисы](../projects/architecture_lab/README.md) |
| Durable Queue Lab | [Фоновые задачи и восстановление](../projects/durable_queue/README.md) |
| Pool Lab | [Пул соединений PostgreSQL](../projects/pool_lab/README.md) |
| StudyHub, Hotel Booking и Share Recipe | [Разборы для защиты проектов](../content/stage-32) |

## Baseline before curriculum population

- 67 discoverable lessons in five modules.
- Six lessons with working Python tasks and hidden tests.
- 61 placeholder lessons.
- Six interview JSON files.
- No SQL runner and no abstraction for multiple execution modes.
- No frontend unit-test command; frontend verification is lint plus production build.

## Commands

```bash
python3 -m pytest backend/tests runner/tests -q
cd frontend && npm run lint && npm run build
python3 tools/validate_content.py
docker compose up --build
python3 scripts/smoke_test.py
```

## Compatibility decisions

1. Existing lesson slugs and saved progress remain valid.
2. New taxonomy metadata is additive; database tables do not require a migration.
3. P2/P3 taxonomy records use `content_status: planned` until authored and are not published as empty pages.
4. SQL Lab выполняет PostgreSQL-задания в отдельном runner. [Границы SQL Runner](../sql_runner/README.md)
5. Hidden tests and solutions remain backend-only and never enter the frontend bundle.
