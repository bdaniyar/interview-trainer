# P9 · Study Materials AI Backend

У команды есть несколько учебных заметок, а их содержимое меняется. Сервис должен ответить по текущей версии доступной заметки, приложить цитату и сохранить результат фоновой индексации, даже если воркеру придётся повторить работу. Одно отдельное действие создаёт учебную карточку только после подтверждения.

В проекте работают FastAPI, PostgreSQL с pgvector, Redis и воркер Celery. Локальная модель цитирует найденный текст, а вектор строится из устойчивого хеша слов. Это детерминированные модели для проверки контракта. Они позволяют проверить ошибки API, очередь и права доступа без обращения к LLM и без ключей. `X-Lab-Actor` выбирает учебную личность в локальном стенде. В сервисе с реальными данными личность определяла бы аутентификация.

## Первый запуск

Понадобятся Docker Engine с Compose v2, `curl` и Python 3.12. Выполняй команды в корне клона. Первая сборка получает зафиксированные базовые образы и пакеты. После сборки сеть приложения изолирована, наружу выходит только HTTP-порт на loopback.

```sh
P9_FILE=projects/study_materials_ai_backend/compose.yaml
P9_PROJECT=pythoria-p9-lab
docker compose -f "$P9_FILE" -p "$P9_PROJECT" build api gateway
docker compose -f "$P9_FILE" -p "$P9_PROJECT" up -d --no-build --wait
curl -fsS http://127.0.0.1:18090/health
```

Ответ содержит `status: ok`, `model_version: fixture-grounded-v1` и `mode: synthetic_offline`. Если порт занят, задай свободный `P9_PORT` до запуска и используй тот же адрес во всех командах. Схема API доступна локально в JSON. [Локальный OpenAPI](http://127.0.0.1:18090/openapi.json)

## Один запрос от начала до конца

```sh
P9_API=http://127.0.0.1:18090
P9_ACTOR='X-Lab-Actor: north-alice'
P9_JOB=$(curl -fsS "$P9_API/documents" -H "$P9_ACTOR" -H 'Content-Type: application/json' \
  -d '{"id":"timeouts","version":1,"text":"Deadline ограничивает общее время ожидания."}' \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["job_id"])')
curl -fsS "$P9_API/jobs/$P9_JOB" -H "$P9_ACTOR"
```

Повторяй `GET /jobs/...`, пока воркер не вернёт `indexed`. Затем запроси ответ как владелец и как другой пользователь.

```sh
curl -fsS "$P9_API/answers" -H "$P9_ACTOR" -H 'Content-Type: application/json' -d '{"question":"deadline"}'
curl -fsS "$P9_API/answers" -H 'X-Lab-Actor: north-bob' -H 'Content-Type: application/json' -d '{"question":"deadline"}'
```

Первый ответ содержит цитату `timeouts`, версия `1`. Второй возвращает `insufficient_evidence`. При повторе первого запроса поле `cache_hit` станет `true`, пока жива запись кэша.

```sh
P9_PROPOSAL=$(curl -fsS "$P9_API/proposals" -H "$P9_ACTOR" -H 'Content-Type: application/json' \
  -d '{"title":"Повторить тему таймаутов"}' | python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])')
curl -fsS "$P9_API/proposals/$P9_PROPOSAL/decision" -H "$P9_ACTOR" -H 'Content-Type: application/json' \
  -d '{"revision":1,"decision":"approve"}'
curl -fsS "$P9_API/proposals/$P9_PROPOSAL/resume" -H "$P9_ACTOR" -H 'Content-Type: application/json' \
  -d '{"revision":1}'
```

После решения статус — `approved`, квитанция пока пуста. После продолжения статус — `applied`, есть `receipt`. Повтори последнюю команду и сравни квитанции. Для свежего предложения проверь `decline` и увидишь `409` при попытке продолжить действие. Найди связанные этапы запроса в `docker compose -f "$P9_FILE" -p "$P9_PROJECT" logs api worker`; JSON-трассы связывает `trace_id`.

## Оценка и сбой

Останови пример и создай отдельный стенд для проверки с чистой БД. Последняя команда запускает ещё один одноразовый проект на свободном локальном порту.

```sh
docker compose -f "$P9_FILE" -p "$P9_PROJECT" down
P9_PROJECT=pythoria-p9-eval
export P9_FAULTS=1
docker compose -f "$P9_FILE" -p "$P9_PROJECT" build api gateway
docker compose -f "$P9_FILE" -p "$P9_PROJECT" up -d --no-build --wait
python3 -m projects.study_materials_ai_backend.verify --split dev
python3 -m projects.study_materials_ai_backend.verify --load
docker compose -f "$P9_FILE" -p "$P9_PROJECT" --profile verification run --rm verify
python3 -m projects.study_materials_ai_backend.release_drill --reuse-project-build "$P9_PROJECT"
```

Набор включает 6 dev, 30 отложенных вопросов и 21 проверку поведения и границ доступа. Скрипт ожидает точную ссылку на версию и правильный ответ в фиксированном наборе. Нагрузочный прогон делает 100 запросов с конкурентностью 4. Он показывает p50 и p95 отдельно для cache hit и cache miss. TTFT и токены отсутствуют, потому что fixture отвечает целиком и не токенизирует текст. Нулевая платная стоимость относится к этому прогону.

`release_drill` проверяет повтор фоновой индексации после ошибки между записью фрагмента и его активацией. Затем он моделирует потерю ответа после сохранения учебной карточки, проверяет отказ новой версии модели, восстанавливает предыдущий снимок PostgreSQL и повторяет проверки доступа. В обычном запуске тестовые флаги выключены.

Остановить локальный стенд с сохранением данных можно командой `docker compose -f "$P9_FILE" -p "$P9_PROJECT" down`. [Архитектура и компромиссы](DESIGN.md) · [Диагностика и восстановление](RUNBOOK.md) · [Проверки P9](../../docs/AI_R5_P9_VERIFICATION.md)
