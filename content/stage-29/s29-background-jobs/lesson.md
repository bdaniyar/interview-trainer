# Background jobs

## Суть

Фоновая работа отделяет принятие business operation от её дальнейшего исполнения. Архитектура должна назвать устойчивый intent, владельца работы, retry budget и наблюдаемое terminal state.

## Учебные цели

Включить job queue в архитектуру запроса, определить момент приёма и завершения и выбрать границу retry. Связать backlog, worker concurrency и ограничение downstream.

## Зачем это нужно backend-разработчику

Создание брони не ждёт внешнего уведомления. Пользователь быстрее получает ответ, но ожидаемое уведомление должно оставаться доступным для повторных попыток после сбоя.

## Теория

### Что это

Фоновая работа отделяет принятие business operation от её дальнейшего исполнения. Архитектура должна назвать устойчивый intent, владельца работы, retry budget и наблюдаемое terminal state.

### Как работает

Booking service COMMIT-ит booking+outbox. Relay независимо claim-ит event с SKIP LOCKED, lease и generation, отправляет HTTP вне transaction и guarded ack-ает успех. Падение процесса оставляет intent; истечение lease позволяет новому owner повторить тот же event_id.

Успешная доставка response не всегда наблюдаема producer: receiver мог COMMIT до timeout. Inbox на notification стороне дедуплицирует effect. Для произвольного внешнего сервиса без такого контракта остаётся неопределённый исход и reconciliation.

В job queue Stage 20 heartbeat продлевает вычислительный lease, attempts ограничивает retry, stale generation не может finish. В architecture relay короткий HTTP deadline меньше lease, пять deliveries затем failed; это отдельный простой протокол, а не бесконечный background callback.

### Важный нюанс / ограничение

Работа после response в памяти процесса не даёт durable recovery. Наличие worker требует ещё ownership, устойчивого state и ясной границы эффекта.

## Модель понимания

HTTP подтверждает принятие задачи, durable запись переживает процесс, lease ограничивает владельца попытки, а состояние failed показывает, что автоматический бюджет закончился.

## Что нужно знать на Junior

### Обязательно

Job должна иметь durable identity, state, attempts и наблюдаемый результат. Worker владеет работой ограниченное время. Число процессов и inflight ограничивают нагрузку, а возраст ready queue показывает задержку, которую не видно по HTTP latency.

## Примеры кода

Из корня репозитория запустите конкретный исполняемый пример на настоящих PostgreSQL и HTTP:

```sh
scripts/test_architecture_lab.sh -k 'producer or retry_budget'
```

Полный workflow, endpoints и сравнение двух вариантов описаны в `projects/architecture_lab/README.md`. Test project использует собственный tmpfs и не читает SQLite Pythoria. Соответствующий тест проверяет состояние базы и выводит фактическое число запущенных сценариев.

## Типичные ошибки

Считать 202 завершённой работой — скрыть eventual state от клиента. Поставить job отдельно от business COMMIT — допустить потерянный intent. Не ограничивать retries и concurrency — усилить отказ downstream. Проверять лишь длину очереди — не заметить старую застрявшую работу.

## Практика

Relay временно недоступен. Вы создали бронь с ключом `background-one` и получили 201. Какие строки уже должны быть зафиксированы? Как станет заметно, что доставка закончилась или исчерпала пять попыток?

<details>
<summary>Сверка рассуждения</summary>

Booking и outbox зафиксированы вместе. Уведомление ещё может отсутствовать. Отдельный процесс поднимет отправку; статус delivered или failed и число попыток показывают исход, а возраст готовой очереди помогает заметить задержку.

</details>

## Вопросы с собеседований

1. Какой набор состояния должен пережить падение фонового worker?
2. Что означает failed после пяти попыток в учебном relay?

## Хорошие ответы

<details>
<summary>Раскрыть ответы</summary>

Сохраняю outbox с ID и status. Worker захватывает попытку с lease и generation, отправляет вне транзакции. После падения новый worker может продолжить, а старый не подтвердит устаревшее состояние отправителя.

Успех не подтверждён после исчерпания бюджета, поэтому relay перестаёт автоматически брать запись. Оператор видит причину и ID. Для неизвестного внешнего эффекта сначала сверяю состояние, затем принимаю решение о повторе с тем же ID.

</details>

## Критерии хорошего ответа

<details>
<summary>Раскрыть критерии</summary>

- Долговечное намерение и попытки
- Lease и generation
- Граница подтверждения
- Видимое terminal state
- Стабильность ID
- Неизвестный эффект требует проверки

</details>

## Задача

Запустите `scripts/test_architecture_lab.sh -k "producer_process_crash or retry_budget"`. Составьте временную шкалу от 201 до повторной попытки. Подпишите состояние outbox после пятой неудачи и что должно оставаться доступно оператору.

Это локальное проектное упражнение с отдельной тестовой базой. Обычный Python Runner не запускает Docker и не оценивает текстовый ответ.

## Шпаргалка

API сохраняет intent, worker claim-ит, продлевает ownership и фиксирует effect. Повтор имеет бюджет и прежний business key. Наблюдайте ready age, running/expired, failed и downstream latency. Быстрый HTTP не означает быструю обработку.

## Источники

- [PostgreSQL 17: locking/SKIP LOCKED](https://www.postgresql.org/docs/17/sql-select.html#SQL-FOR-UPDATE-SHARE).
- [Celery 5.5.3: task reliability](https://docs.celeryq.dev/en/v5.5.3/userguide/tasks.html).

Секции первоисточников сверены 2026-11-16. Практика: PostgreSQL 17.11, SQLAlchemy 2.0.43, FastAPI 0.116.1; точные pins и ограничения находятся в project README. Название architecture pattern не выдаётся за измерение performance или production readiness.
