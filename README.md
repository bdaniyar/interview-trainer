# Python Backend Interview Trainer

Pythoria — локальная платформа подготовки к собеседованиям Intern / Trainee / Junior / Junior+ Python Backend. Программа покрывает Python Core, SQL/PostgreSQL, HTTP/security, FastAPI/Pydantic, SQLAlchemy/Alembic, testing, Redis, Docker/Git/Linux, architecture и честную защиту проектов StudyHub, Hotel Booking и Share Recipe. UX построен вокруг lesson reader, Monaco IDE, xterm.js, автоматической проверки, прогресса, XP и тематического interview mode.

## Что уже работает

- полная taxonomy из 406 стабильных lesson IDs в 33 stages;
- 370 опубликованных уроков; неподготовленные темы остаются `planned` и не открывают пустые страницы;
- 68 рабочих Python/FastAPI/Pydantic/SQLAlchemy/Alembic задачи со starter code, solutions и hidden pytest tests;
- 40 Python code-prediction snippets, 12 asyncio-задач, 50 PostgreSQL practice records (23 задачи подключены к SQL Lab), 59 debugging и 20 architecture scenarios;
- 20 interview sets, включая 25-вопросный Full Junior Interview, Crash Course и Resume Defense;
- Markdown с заголовками, списками, GFM-таблицами, цитатами/callouts, inline code и подсвеченными Python-блоками;
- Monaco Editor: Python highlighting, line numbers, tabs, auto-indent, несколько файлов, dark/light themes;
- file explorer: открыть, создать, переименовать и удалить пользовательский Python-файл;
- xterm.js с командами `python file.py`, `pytest`, `ls`, `pwd`, `clear`;
- отдельные Run и Check, stdout/stderr, exit code, timeout и список pytest-результатов;
- [AI-ментор текущего урока](#ai-ментор) с добровольной отправкой кода и сводки Check через FastAPI;
- SQLite persistence для кода, прогресса, XP, попыток, последнего урока и interview answers;
- resizable sidebar, горизонтальный lesson/IDE split и editor/terminal panels;
- горячие клавиши `Cmd/Ctrl + Enter`, `Cmd/Ctrl + Shift + Enter`, `Cmd/Ctrl + S`;
- responsive sidebar и компактный mobile layout;
- оригинальные interview и code questions;
- Docker Compose с отдельными `frontend`, `backend`, `runner` и одноразовым sandbox-image service.

## Architecture

```text
Browser
  │
  ├── :3000  React / TypeScript / Vinext (Vite)
  │             ├── Monaco Editor
  │             ├── xterm.js
  │             └── React Markdown
  │
  └── :8080  FastAPI (порт 8000 внутри контейнера)
                ├── content/ lesson loader
                ├── POST /api/mentor → OpenAI Responses API (по кнопке «Отправить»)
                ├── SQLAlchemy → SQLite volume
                └── runner:8001 Runner API (сеть Compose)
                           └── Docker Engine
                                └── temporary pythoria-sandbox container
                                     ├── Python 3.12
                                     └── hidden pytest tests
```

FastAPI никогда не исполняет пользовательский Python в собственном процессе. Backend передаёт разрешённую команду, пользовательские файлы и — только для Check — hidden tests отдельному runner service.

## Requirements

Рекомендуемый путь:

- Docker Desktop / Docker Engine с Compose v2;
- не менее 3 GB свободного места для первых image builds;
- свободные порты `3000` и `8080`.

Для локальной разработки без Compose:

- Node.js 22.13+;
- Python 3.11+ (sandbox image использует Python 3.12);
- npm.

## Installation

Клонируй репозиторий и перейди в его корень. Дополнительная конфигурация для Docker-пути не требуется.

Для ручного dev-режима:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

cd frontend
npm ci
```

## Running

Полный безопасный локальный стек:

```bash
docker compose up --build
```

После запуска:

- UI: [http://localhost:3000](http://localhost:3000)
- Backend API: [http://localhost:8080/docs](http://localhost:8080/docs)

Compose публикует UI и Backend API только на IPv4 loopback (`127.0.0.1`). Backend обращается к Runner по `http://runner:8001` внутри сети Compose. Для запуска учебных контейнеров Runner имеет доступ к Docker socket.

Остановка без удаления SQLite volume:

```bash
docker compose down
```

Сбросить локальный прогресс намеренно можно удалением named volume:

```bash
docker compose down --volumes
```

Эта команда необратимо удаляет локальные XP, прогресс и сохранённый код.

### AI-ментор

**Без ключа** уроки, редактор, Run, Check и XP работают как обычно. Отправка вопроса покажет, что ментор не настроен. Открытие карточки, Run, Check и переходы между уроками сами по себе не обращаются к OpenAI.

**Настройка для одного пользователя на своём компьютере.** В корне репозитория рядом с `docker-compose.yml` создай локальный `.env`, если его ещё нет.

```bash
umask 077
test -e .env || cp .env.example .env
git check-ignore .env
```

В текстовом редакторе заполни только пустое значение ключом своего API-проекта OpenAI. В `.env.example` ключ всегда остаётся пустым.

```dotenv
OPENAI_API_KEY=
OPENAI_MODEL=gpt-6.2-sol
```

Запусти из корня и открой [Pythoria](http://localhost:3000).

```bash
docker compose --env-file .env up -d --build --wait --wait-timeout 240
docker compose ps
```

Первый выбор — [GPT‑6.2 Sol](https://developers.openai.com/api/docs/models/gpt-6.2-sol). Чтобы перейти на [GPT‑6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna), замени одну строку в `.env` на `OPENAI_MODEL=gpt-6-luna`. Чтобы отключить ментора, очисти `OPENAI_API_KEY`. После правки пересоздай только FastAPI, сохранив том с прогрессом.

```bash
docker compose --env-file .env up -d --no-deps --force-recreate --wait backend
```

Переменные оболочки имеют приоритет над `.env`. Проверь, нет ли старых значений в терминале. Backend использует ровно `OPENAI_MODEL`. Доступ зависит от проекта OpenAI. При отсутствии модели или доступа появится ошибка без автоматической замены.

**Какие данные уходят.** Браузер отправляет `POST /api/mentor` прямо в FastAPI. Сервер находит опубликованный урок по slug. В OpenAI уходят фиксированная инструкция, название, учебная цель, краткое условие, твой вопрос и фрагменты последних двух пар вопрос–ответ. Ментор видит только этот контекст. Ответ может содержать ошибки. Выполнение, оценка и XP по-прежнему зависят от Run и Check.

| Галочка | Что она добавляет на одну отправку |
| --- | --- |
| Код | Текст открытого файла Python, текущий SQL, черновик Index Lab или SQL одной выбранной сессии Transaction Lab. Остальные файлы, схемы и результаты запросов не передаются. |
| Последний Check | Статус и, если известны, числа пройденных и всех проверок. Без вывода терминала, имён тестов, подсказок и решений. В Transaction Lab доступен только Check A в сессии A. Код мог измениться после проверки. |

Обе галочки изначально выключены. При отсутствии редактора или безопасной сводки можно спросить без них. Фильтр блокирует некоторые токены и приватные ключи, но может ошибиться. **Не вставляй секреты или личные данные** даже в вопрос. При снятой галочке исходное вложение не добавляется, однако прошлые реплики могут его цитировать. «Очистить диалог», смена урока и перезагрузка очищают локальную историю. При смене урока браузер отменяет запрос. Заметив разрыв соединения, FastAPI отменяет ожидание SDK и освобождает слот. Уже отправленные данные отозвать нельзя. Отмена не гарантирует прекращения обработки или возврата оплаты у провайдера.

Приложение не пишет диалог в БД, файлы или localStorage. SDK работает с `store=False` без серверного ID разговора, инструментов, загрузки файлов и выполнения кода моделью. На обработку запроса у провайдера распространяются [правила OpenAI](https://developers.openai.com/api/docs/guides/your-data).

| Ограничение | Значение |
| --- | --- |
| Вопрос / снимок кода | 1 500 / 6 000 символов. Слишком длинный код можно не прикладывать. |
| История | До 4 реплик по 800 символов с начала каждой, только завершённые пары. |
| Вход | До 48 КиБ тела HTTP. До 10 000 символов сериализованного `input` с контекстом урока и разметкой JSON. Фиксированная инструкция учитывается отдельно. |
| Ответ | `max_output_tokens=1200`, включая рассуждение. `reasoning.effort=low`. Таймаут 30 секунд. |
| Частота | До 8 обращений за скользящие 60 секунд и 2 одновременно на процесс FastAPI, суммарно на все вкладки. После перезапуска счётчик пуст. |

При 429, таймауте, сетевой ошибке и неполном ответе скрытых повторов нет (`max_retries=0`). Локальные лимиты не гарантируют жёсткого потолка расходов. Оставь один процесс FastAPI. Ключ передаётся только сервису `backend` при запуске. Не добавляй его в `NEXT_PUBLIC_*`, аргументы сборки или окружение Runner. Не публикуй `.env`, вывод `docker compose config` и `docker inspect` с секретами. У приложения нет пользовательской авторизации. Не открывай порты за пределы loopback, через внешний прокси или туннель. Для общего доступа сначала нужны авторизация, изоляция пользователей и квоты.

**Один ручной платный smoke-тест по твоему решению.**

1. Открой [урок об изменяемости](http://localhost:3000/?lesson=mutability-references) и «AI-ментор». Для чистой истории перезагрузи страницу. Запомни время UTC и выбранный API-проект.
2. Оставь обе галочки пустыми. Введи «Почему изменение списка видно через другое имя? Дай один следующий шаг». Нажми «Отправить» **один раз**. Ожидается короткое объяснение по-русски. При ошибке проверь настройки до новой попытки.
3. Выполни `docker compose logs --since=5m backend | grep 'mentor model='`. При наличии `usage` в строке будут только модель, входные и выходные токены и исход. Сверь в [OpenAI Platform](https://platform.openai.com/usage) тот же проект, интервал UTC и модель. В **Analytics → Usage** смотри токены, в **Analytics → Spend** — расход. Для общей аналитики организации выбери нужный проект в фильтре. Могут потребоваться права на просмотр и время на обновление [отчёта](https://help.openai.com/en/articles/10478918-reviewing-api-usage-and-costs).

Пример оценки для короткого запроса GPT‑6.2 Sol по стандартной [цене](https://developers.openai.com/api/docs/models/gpt-6.2-sol) без поправок на кэш. При 2 000 входных и 400 выходных токенов получится `(2000 × $2 + 400 × $10) / 1 000 000 ≈ $0.008`. Это условный расчёт. Фактическая сумма зависит от тарифа, кэша и учёта на стороне OpenAI.

### Development mode

Запусти три процесса в отдельных терминалах из корня проекта.

Runner без Docker sandbox — только для доверенных примеров и тестов. При таком запуске код выполняется с правами локального пользователя и может читать доступные ему файлы. Работай в каталоге без ключей. Для ментора с ключом используй Compose.

```bash
RUNNER_MODE=local python -m uvicorn runner.app.main:app --reload --host 127.0.0.1 --port 8001
```

Backend:

```bash
DATABASE_URL=sqlite:///./backend/data/dev.db \
CONTENT_ROOT="$PWD/content" \
RUNNER_URL=http://localhost:8001 \
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

Frontend:

```bash
cd frontend
NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev
```

## Project structure

```text
.
├── frontend/                 # React, Monaco, xterm, Markdown UI
│   ├── app/components/
│   └── Dockerfile
├── backend/
│   ├── app/
│   │   ├── content.py        # discovery/loading of lesson folders
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── main.py           # FastAPI endpoints
│   │   └── runner_client.py
│   └── tests/
├── runner/
│   ├── app/main.py           # execution limits and Docker lifecycle
│   ├── sandbox/Dockerfile    # Python + pytest image
│   └── tests/
├── content/
│   ├── curriculum.json       # полная taxonomy и planning status
│   ├── interview_sets.json   # тематические interview collections
│   ├── practice_banks.json   # SQL/debug/testing/architecture banks
│   ├── course.json           # сгенерированный published snapshot
│   └── <stage>/<lesson>/
├── scripts/smoke_test.py
├── tools/validate_content.py
├── tools/learning_materials.py       # reviewed Learn copy and Junior answer levels
├── tools/personalize_examples.py
├── tools/export_course_snapshot.py
├── docs/CONTENT_INVENTORY.md
├── docs/SQL_RUNNER_DESIGN.md
└── docker-compose.yml
```

## Content format

Каждый урок изолирован в отдельной директории:

```text
content/python-model/iterator-protocol/
├── lesson.md
├── metadata.json
├── interview.json            # optional
├── starter/
│   ├── main.py
│   └── service.py            # optional
├── tests/
│   └── test_main.py          # never returned to the browser
└── solution/
    └── main.py               # optional original solution
```

`metadata.json`:

```json
{
  "id": "backend-interview.4.2.iterator-protocol",
  "slug": "iterator-protocol",
  "title": "Iterator protocol",
  "module_slug": "stage-04",
  "module_title": "Stage 4 · Iteration, Generators, Exceptions and Context Managers",
  "order": 42,
  "priority": "P0",
  "interview_probability": "very_high",
  "market_frequency": "very_common",
  "market_evidence": "Python указан в 18/18 primary вакансий...",
  "prerequisites": ["backend-interview.4.1.iterable-vs-iterator"],
  "modes": ["learn", "interview", "practice"],
  "tracks": ["full", "interview_crash_course"],
  "content_status": "complete",
  "last_verified": "2026-08-27",
  "duration": 12,
  "xp": 25,
  "topics": ["Iterable", "Iterator", "StopIteration"],
  "description": "Iterable, iterator, __iter__, __next__ и StopIteration.",
  "has_task": true,
  "has_solution": true
}
```

Backend сканирует `metadata.json` при запросе, поэтому новый материал появляется без правок в React. `slug` — неизменяемый persistence key для progress/code; `id` — стабильный curriculum identifier. `curriculum.json` хранит taxonomy и planning status, lesson directories — опубликованный material, а `course.json` является только generated snapshot.

Lesson reader поддерживает два режима. **Learn** показывает теорию, примеры, характерные ошибки, практику и ответы с progressive disclosure. **Review** оставляет prediction/practice/task/interview blocks без подсказок; good answer и rubric раскрываются вручную.

Обязательный порядок `lesson.md`:

```text
Learning objectives
Theory
  Что это
  Как работает
  Пример
  Важный нюанс / limitation
  Где используется в backend (только при естественной связи)
Mental model
Что нужно знать на Junior
Code examples
Common mistakes
Practice
Code prediction / SQL practice (если применимо)
Interview questions
Good answers
Expected answer rubric
Задача
Cheat sheet
Sources
```

## Adding lessons

При создании или редактуре урока используй [педагогический стандарт Pythoria](docs/LEARNING_STANDARD.md) и [шаблон с чек-листом автора](docs/content-quality/LESSON_TEMPLATE.md).

1. Сначала найди тему по `id`, `slug` и title в `content/curriculum.json`; duplicate запрещён.
2. Для planned record сохрани существующий ID/slug и переведи `content_status` в `complete` только после готовности материала.
3. Создай/обнови lesson directory, `lesson.md`, `metadata.json`, `interview.json` и `starter/main.py`.
4. Сохрани обязательные секции из Learn-flow выше. Theory должна сама объяснять concept; rubric не заменяет материал. `Code examples` обязан иллюстрировать именно этот subtopic: stage-wide дубликаты validator отклоняет.
5. Не переименовывай опубликованный slug: иначе потеряется связь с сохранённым progress/code.
6. Редактируй комплект урока в его опубликованной папке. Сверь вывод примеров, вопросы интервью и критерии проверки с задачей и теорией. [Правила curation](docs/content-quality/IMPLEMENTATION.md)
7. Выполни обязательные примеры в указанном в уроке окружении. После содержательной проверки обнови результаты в [аудите материалов](docs/content-quality/LEARNING_AUDIT.md).
8. Запусти `python3 tools/validate_content.py` и `python3 tools/export_course_snapshot.py`.

Для будущего импорта материала формата `TOPIC:` / `MATERIAL:` сначала ищи урок по slug/title, затем разделяй текст на theory, examples, interview notes и task. Не создавай второй урок с той же темой.

## Adding tasks

1. Положи стартовые пользовательские файлы в `starter/`.
2. Опиши контракт в `lesson.md` под заголовком `## Задача`.
3. Добавь тесты в `tests/`.
4. При необходимости добавь оригинальное решение в `solution/`.
5. Установи `has_task: true` и `has_solution` в metadata.
6. Проверь как неправильное, так и правильное решение через UI или smoke-test.

File API принимает максимум 24 файла, 100 KB на файл и 500 KB на workspace. Абсолютные пути, `..` и неизвестные расширения отклоняются.

## Adding interview questions

`interview.json` хранит `question`, `level`, `priority`, `interview_probability`, `short_answer`, `junior_answer`, `follow_up_question`, `follow_up_answer`, краткий список `answer`, структурированный `expected_answer`, tags и sets. `expected_answer` содержит `must_mention`, `good_additions`, `common_wrong_answers`, `red_flags` и `follow_up_questions`. ID вопроса формируется стабильно как `<lesson-slug>:<index>`, поэтому не переставляй существующие вопросы без миграции progress.

Тематические collections определены в `content/interview_sets.json`. Full Junior Interview содержит ровно 25 curated questions; frontend позволяет переключать набор без внешнего LLM.

## Writing hidden tests

Тесты — обычный pytest:

```python
import pytest
from main import Countdown


def test_iteration_order():
    assert list(Countdown(3)) == [3, 2, 1]


def test_stop_iteration():
    iterator = Countdown(0)
    with pytest.raises(StopIteration):
        next(iterator)
```

Рекомендации:

- тестируй observable contract, а не внутреннюю реализацию;
- добавляй happy path, boundary и failure cases;
- не используй сеть и внешние сервисы;
- не полагайся на порядок запуска тестов;
- не импортируй зависимости, которых нет в sandbox image;
- сохраняй тесты только в `tests/`: endpoint урока их не раскрывает.

Sandbox Python 3.12 содержит pytest 8.4, FastAPI 0.116, Pydantic 2.11, SQLAlchemy 2.0.43, Alembic 1.19 и HTTPX 0.28. Версионно чувствительный material должен использовать именно Pydantic v2 и SQLAlchemy 2.x APIs.

## SQL practice

Начните с 10.1. В 10.2 откройте **База данных → Таблица → orders**. В Database Explorer найдите первичный ключ (PK), перейдите по внешнему ключу (FK) **users (id)** и сравните строки. В **query.sql** нажмите Run для просмотра результата, затем Check для проверки на нескольких наборах. Reset восстановит исходные данные, сохранив черновик в этом браузере и статус решения на сервере.


SQL Lab работает в уроках 10.2 (SELECT/AS), 10.3 (WHERE), 10.4 (NULL), 10.5 (ORDER BY/LIMIT/OFFSET), 10.6 (DISTINCT), 10.7 (агрегаты), 10.8 (GROUP BY), 10.9 (HAVING), 10.10 (INNER JOIN), 10.11 (LEFT JOIN), 10.12 (RIGHT/FULL JOIN) и 10.13 (SELF JOIN), затем 10.14–10.24 (подзапросы, EXISTS, CTE/рекурсия, CASE, множества и окна): Monaco SQL, Run, Explorer, Reset и настоящий Check на публичных/скрытых наборах. Каждая сессия и каждый Check case выполняются в отдельном PostgreSQL 17 sandbox. Все 23 урока используют неизменный `shop-v1`.

В банке `content/practice_banks.json` сохранены прежние 49 записей и добавлена `sql.set.50`; подключена одна задача на каждый из 23 уроков. Остальные пока являются дополнительной практикой. У SQL отдельные черновики в браузере и отдельный прогресс задач; Run не определяет правильность, SQL Check не начисляет XP.

Запуск: `docker compose up -d --build --wait`. Подробности: [SQL Workspace](docs/SQL_WORKSPACE.md), [реестры, grader и hidden fixtures](docs/SQL_GRADING.md), [границы SQL Runner](sql_runner/README.md). SQL выполняется в PostgreSQL, а SQLite хранит только состояние приложения. FULL JOIN с несовпадениями с обеих сторон разбирается на независимых SELECT/VALUES: FK users/orders не допускает заказа без владельца. Check урока 10.12 оценивает существующую RIGHT JOIN задачу, а FULL-сверка и ON/WHERE остаются дополнительной практикой.

## Transaction Lab

После JOIN в 10.11 и окон в 10.21 и 10.24 перейдите к 10.25. Здесь учебная база для записи отделена от `shop-v1`. В Transaction Lab есть два
редактора Monaco с отдельными соединениями PostgreSQL. Вы можете удержать
блокировку в A, запустить B и отпустить блокировку через COMMIT или ROLLBACK.
Timeline показывает наблюдения PostgreSQL, результаты и SQLSTATE.

Check в 10.25, 11.11 и 11.17 использует по шесть одноразовых баз. Выполнение
сохраняется в Pythoria, SQL XP отключён. Черновики A и B сохраняются
в браузере. Контракты и локальные команды приведены в
[документации Transaction Lab](transaction_lab/README.md).

## PostgreSQL Stage 11

Все 17 уроков опубликованы. В темах о ключах, нормализации, B-tree,
селективности, пуле, пагинации и JSONB есть выполняемые примеры с ожидаемыми
результатами. Запуск проверки и покрытие перечислены в
[отчёте по Stage 11](docs/PHASE9B_VERIFICATION.md).

## Индексы, планы и конкурентность

В 11.4–11.8 и 11.15 работают шесть заданий с реальными планами PostgreSQL
и независимым Check. В 11.11 два сеанса проверяют сохранение двух обновлений.
В 11.14 проверьте освобождение соединений в отдельном FastAPI-проекте.
[Индексная лаборатория](index_lab/README.md) · [Практика пула](projects/pool_lab/README.md)

## Workers and durable jobs (Phase 8C)

Все 12 уроков Stage 20 переработаны: BackgroundTasks, Celery, Redis/RabbitMQ/Kafka,
retry, idempotency, periodic jobs, outbox и отдельный раздел о lease/heartbeat/fencing.
Пять новых задач работают в обычном четырёхсекундном Python Run/Check.

[Durable Training Job Queue](projects/durable_queue/README.md) — отдельный локальный
FastAPI/PostgreSQL/SQLAlchemy проект с несколькими worker processes, atomic claim,
восстановлением после crash и защитой от stale owner. Реальные project/broker tests:
`scripts/test_durable_queue.sh`, `scripts/test_queue_brokers.sh`.
Проверка persistent-volume restart: `python3 projects/durable_queue/check_restart.py`.
Проверенные сценарии и ограничения: [Phase 8C verification](docs/PHASE8C_VERIFICATION.md).
Эти Docker-среды не подключаются к SQLite Pythoria; Python Runner сохраняет прежние
ограничения сети, памяти и времени.

## Architecture and service boundaries (Phase 8D)

16 конспектов Stage 27/29 разбирают monolith/modular monolith, microservices,
layered architecture, DI, Repository/Adapter, stateless scaling, booking и outbox.
Опубликованы подготовленные Microservices, Repository и Adapter; остальные
неподготовленные темы сохраняют прежний статус.

[Booking architecture lab](projects/architecture_lab/README.md) реализует один
workflow в двух вариантах: modular monolith и два bounded services. У сервисов
разные БД/роли, явный HTTP-контракт и outbox/inbox; в монолите booking и notification
делят одну транзакцию. Сравнение проверяется реальными timeout, duplicate, crash,
restart и concurrent booking тестами: `scripts/test_architecture_lab.sh`.
Проверка независимого deployment и сохранности данных:
`python3 projects/architecture_lab/check_deployment.py`.
Границы учебного стенда и результаты: [Phase 8D verification](docs/PHASE8D_VERIFICATION.md).

## Priorities and planned content

- `P0` — обязательно для уверенного Junior interview;
- `P1` — часто встречается или заметно усиливает кандидата;
- `P2` — полезно для Junior+ или конкретного проекта;
- `P3` — bonus/advanced и не блокирует отклики.

P2/P3 metadata уже зарегистрирована, но `content_status: planned` исключает её из navigation. Чтобы опубликовать такой lesson, сначала добавь полный материал и только затем смени status; content validator не допускает пустые P0/P1 страницы.

## Python runner security

Каждый Run/Check создаёт отдельный временный Docker container. Применяются:

- `network_disabled=True`;
- 128 MB memory и такой же memory+swap limit;
- 0.5 CPU через `nano_cpus`;
- максимум 64 процесса;
- non-root UID/GID `65532`;
- dropped Linux capabilities;
- `no-new-privileges`;
- отдельный `tmpfs` для `/tmp`;
- 4-секундный timeout;
- stdout/stderr обрезаются после 32 KB;
- только allowlisted команды `python` и `pytest` без shell-интерпретации;
- container принудительно удаляется после попытки;
- hidden tests добавляются только runner-стороной.

Docker socket является сильной границей доверия. Runner service имеет к нему доступ, поэтому его API нельзя публиковать в недоверенную сеть. Для production runner следует размещать на отдельном worker host или заменять Docker socket на специализированный sandbox orchestrator.

## Database

SQLite хранится в named volume `pythoria_data`. Основные таблицы:

- `user_state` — XP, theme, last lesson;
- `lesson_progress` — status, theory/task completion;
- `code_files` — пользовательские файлы по lesson slug;
- `attempts` — Run/Check history и результаты;
- `interview_progress` — ответы и completion.
- `sql_attempts` — отдельная история SQL Check;
- `sql_task_progress` — независимое завершение SQL-задач.

XP начисляется идемпотентно: +5 за первую отметку теории, +20 за первое успешное решение Python-задачи, +5 за первый ответ на interview question. SQL Check XP не начисляет.

## Tests and verification

Unit/API tests:

```bash
python -m pytest backend/tests runner/tests -q
```

Content schema и все reference solutions:

```bash
python3 tools/validate_content.py --run-solutions
```

Проверки и сборка frontend

```bash
cd frontend
npm test
npx tsc --noEmit
npm run lint
npm run build
```

**Сквозная проверка ментора без ключа и расходов.** После сборки в том же терминале из `frontend` запусти `npm run start -- --port 13781`. Во втором терминале из корня проекта с активным тестовым окружением выполни

```bash
python -m pip install playwright==1.62.0
python -m playwright install chromium
python -m scripts.smoke_mentor
```

Если Chromium уже установлен, пропусти загрузку браузера и укажи его путь, например `SQL_TEST_CHROME=/usr/bin/chromium python -m scripts.smoke_mentor`. Скрипт связывает Chromium с FastAPI через TestClient, использует временную SQLite и запускает только доверенный стартер `mutability-references` с настоящими тестами. HTTP-транспорт OpenAI заменён на mock. Скрипт проверяет ноль обращений при открытии, Run и Check, ровно одно при первой отправке, выбор вложений, продолжение без вложений на 390 px и ошибку без ключа. Он также сравнивает число отправок из браузера и запросов к mock, проверяет сообщение об исчерпанной квоте без повтора и чистый диалог после перехода «Далее». После проверки останови тестовый UI сочетанием Ctrl+C.

Проверка Python Runner из контейнера Compose:

```bash
docker compose exec -T runner python -c 'from urllib.request import urlopen; print(urlopen("http://127.0.0.1:8001/health", timeout=5).read().decode())'
```

End-to-end smoke-test сохраняет код и завершает задачу `is-vs-eq`. Запускай его на одноразовом стенде с отдельной базой:

```bash
python scripts/smoke_test.py
```

В ручном dev-режиме укажи `PYTHORIA_SMOKE_API_ORIGIN=http://localhost:8000` перед командой.

Smoke-test проверяет ответ UI и состояние Backend API, 370 опубликованных уроков, 20 наборов собеседований, сохранение файлов и прогресса. Вызовы Run, Check и терминала проверяют Runner через Backend API, включая stdout, SyntaxError, провал и успешное прохождение скрытых тестов.

Трек [AI Engineering](docs/AI_TRACK.md) открывается из верхней панели Pythoria. R4 включает 58 из 72 запланированных уроков (AI1–AI8) и семь локальных проектов. [P6 сравнение LangChain и прямого SDK](projects/langchain_comparison/README.md). [P7 локальный помощник и MCP](projects/multi_tool_assistant/README.md). [Проверки R4](docs/AI_R4_VERIFICATION.md). [P1 LLM Chat API](projects/chat_api/README.md) разбирает контракт чат-сервиса и streaming. [P2 Structured Trip Extraction](projects/trip_extraction/README.md) показывает, как проверить структурированный ответ и оценить регрессии на фиксированном наборе запросов. [P3 Controlled Booking Assistant](projects/booking_assistant/README.md) объединяет авторизованные tools, ограниченный async loop и изоляцию истории. [P4 PostgreSQL Vector Search](projects/vector_search/README.md) проверяет exact и HNSW на PG17. [P5 Document Knowledge Assistant](projects/document_rag/README.md) связывает гибридный поиск, актуальные цитаты и офлайн-оценку на русском, казахском и английском. [Проверки R3](docs/AI_R3_VERIFICATION.md).

В R5 доступны все 72 урока AI Engineering, 63 с Check. AI9 завершает проект P8 с восстановлением после остановки процесса. AI10 ведёт к P9, локальному AI backend с Postgres/pgvector, Redis/Celery, цитатами и одним подтверждаемым действием. [P8 Durable LangGraph Workflow](projects/durable_langgraph_workflow/README.md) · [P9 Study Materials AI Backend](projects/study_materials_ai_backend/README.md) · [Практики AI10](docs/AI_TRACK.md)

## Лицензия

Код Pythoria и оригинальные учебные материалы распространяются по лицензии MIT. [Текст лицензии](LICENSE)
