# Проверка трёх интерактивов Backend

В браузере все переходы вычисляются локально. Учебные данные не попадают в SQL Lab, редактор и прогресс. Таблицы для сравнения лежат в `frontend/tests/backendExperiments.json` и импортируются только из тестов.

## Что сверяем

- **10.11.** В PostgreSQL 17.11 загружаем схему и данные `sql_runner/resources/shop-v1`. Для трёх статусов, трёх вариантов условия и двух наборов пользователей проверяем все 18 упорядоченных результатов. Для `paid` получаем 5 строк с условием в ON, 3 с WHERE и 4 с WHERE и дополнительным OR. Покупатель 5 добавляется только в тестовую БД. На экране показан логический разбор запроса. Планировщик волен выбрать другой порядок исполнения.
- **16.8.** SQLAlchemy 2.0.43 с настройками по умолчанию. Проверяем восемь последовательностей на PostgreSQL с READ COMMITTED и отдельно на файловой SQLite из урока. Для каждого шага сохраняем загруженные атрибуты через `inspect`, состояние объекта, DML и SELECT автора, сигналы commit и rollback, строку A и чтение через отдельное соединение B. Служебный запрос для наблюдения A в журнал шага не входит. Новая таблица в каждом опыте даёт первый ключ 1. После rollback повторная вставка в PostgreSQL получает 2, если до отката был INSERT, и 1, если объект только добавили в сессию. После commit атрибуты помечены как expired, поэтому скрипт не читает их через дескрипторы и не вызывает лишнего SELECT.
- **20.5.** Локальный `TestClient` вызывает настоящий обработчик POST /jobs из `projects/durable_queue`. Используем DDL таблиц проекта и PostgreSQL. Меняются ключ, поле n и факт доставки первого ответа. Для восьми сочетаний сверяем статусы, соответствие UUID условным J1 и J2, содержимое jobs и результаты worker в effects. Потерю моделируем игнорированием ответа после успешной записи. Доставка по сети и сбои внешних потребителей здесь не проверяются. В отпечатке все остальные входы постоянны.

## Как повторить сверку

Нужны Docker с локальным образом `pythoria-sql-sandbox:phase1` из проекта, Python 3.12 с зависимостями `requirements-dev.txt` и установленные зависимости фронтенда. В примере используется одноразовая база на случайном порту loopback. Данные синтетические. Аутентификация trust допустима только на изолированном тестовом компьютере без посторонних процессов или контейнеров. Выполни из корня репозитория в Bash.

```bash
(
  set -eu
  db=$(docker run --pull=never --detach --rm --publish 127.0.0.1::5432 \
    --tmpfs /var/lib/postgresql/data:rw,nosuid,nodev,noexec,size=256m \
    -e PGDATA=/var/lib/postgresql/data/lab -e POSTGRES_DB=pythoria_experiments \
    -e POSTGRES_HOST_AUTH_METHOD=trust --entrypoint /usr/local/bin/docker-entrypoint.sh \
    pythoria-sql-sandbox:phase1 postgres)
  trap 'docker stop "$db"' EXIT
  port=$(docker port "$db" 5432/tcp)
  for i in {1..30}; do
    if docker exec "$db" pg_isready -h 127.0.0.1 -U postgres -d pythoria_experiments; then break; fi
    sleep 1
  done
  python scripts/verify_backend_experiments.py --port "${port##*:}"
)
(cd frontend && npm test -- tests/backendExperiments.test.tsx)
```

Скрипт создаёт новые схемы только в `pythoria_experiments` на 127.0.0.1. Контейнер останавливается при выходе, временные данные исчезают. При намеренной смене исходных примеров добавь к команде Python флаг `--write`, изучи diff и повтори проверку без флага.
