# Outbox design

## Суть

В system design outbox закрывает разрыв между локальным COMMIT business data и намерением сообщить об этом другому сервису. Он не объединяет две service DB в одну transaction.

## Учебные цели

Проследить booking и event intent в одной transaction, затем отдельную доставку в notification service. Проверить producer crash, потерянный ответ receiver, duplicate event и terminal failure relay.

## Зачем это нужно backend-разработчику

Сервис-получатель сохранил уведомление, но отправитель не получил ответ. Чтобы восстановиться, отправитель должен повторить ту же логическую доставку, а получатель безопасно определить уже применённый эффект.

## Теория

### Что это

В system design outbox закрывает разрыв между локальным COMMIT business data и намерением сообщить об этом другому сервису. Он не объединяет две service DB в одну transaction.

### Как работает

BookingService сохраняет outbox event рядом с booking. Relay получает короткий lease, COMMIT-ит claim, отправляет event и затем подтверждает delivery guarded generation. Это позволяет producer умереть после COMMIT без потери intent.

После receiver COMMIT и до ack возможен дубль. Notification service хранит event_id+hash и notification effect в своей transaction, поэтому одинаковый повтор не создаёт второй effect, а другой payload с тем же ID конфликтует. Дедупликация должна жить достаточно долго для допустимого replay.

Backlog age показывает задержку доставки лучше одного count: маленькая очередь может содержать одну очень старую poison event. Failed state после retry budget должен быть виден оператору. Повтор failed event сохраняет её ID; новый ID превращает retry в другую операцию.

Для payment события нужен provider_event_id и локальный ledger/transition с outbox. Это отдельный контракт; учебная notification не выполняет реальных платежей и не доказывает exactly-once у внешнего провайдера.

### Важный нюанс / ограничение

Outbox сохраняет намерение отправить событие. В лаборатории у relay есть пять попыток. Если получатель всё время недоступен, он не получит ни одной копии. А если ответ потеряется уже после записи, получатель может увидеть дубликат. Поэтому ему нужна проверка `event_id` и запись результата в одной транзакции.

## Модель понимания

Три состояния наблюдаются независимо: бизнес-транзакция producer, отметка relay и эффект consumer. Один event ID соединяет повторы на границах.

## Что нужно знать на Junior

### Обязательно

Событие имеет стабильный ID, version/schema, correlation и понятный business identity. Receiver объединяет inbox и effect своим COMMIT. Статус delivered означает подтверждённую доставку по конкретному контракту, а failed сохраняется для диагностики и безопасного операторского решения.

## Примеры кода

Из корня репозитория запустите конкретный исполняемый пример на настоящих PostgreSQL и HTTP:

```sh
scripts/test_architecture_lab.sh -k 'timeout'
```

Понадобится Docker Compose. Ожидайте `1 passed`. В тесте `unknown_timeout` получатель фиксирует уведомление и задерживает ответ. Отправитель дожидается тайм-аута, затем повторяет доставку. До и после повтора в таблице уведомлений одна строка. Задержку между попытками тест сокращает изменением `available_at`. Код доступен в `projects/architecture_lab/tests/test_workflow.py`.

## Типичные ошибки

Отметить delivered до HTTP — потерять событие при crash. Создать новый event ID на каждом retry — обойти inbox. Принять прежний ID с изменённым payload — смешать разные события. Удалить inbox ради повторной отправки — разрешить второй business effect.

## Практика

Получатель зафиксировал событие типа `booking.created`, но его HTTP-ответ потерялся. Назовите, в каких хранилищах уже есть запись, можно ли отметить delivered и какой UUID события должен использовать следующий вызов.

<details>
<summary>Сверка рассуждения</summary>

У producer уже есть booking и outbox, у consumer inbox и уведомление. Пока успешный ответ не получен, relay не может доказать delivered. Повторяет прежний event ID, consumer проверяет его и payload и не создаёт второе уведомление.

</details>

## Вопросы с собеседований

1. Почему outbox нельзя отметить delivered до отправки?
2. Что произойдёт при том же event ID, но другом payload?

## Хорошие ответы

<details>
<summary>Раскрыть ответы</summary>

Ставлю delivered после подтверждённого результата. Если ответ потерялся, тот же ID повторяется. Получатель атомарно сохраняет inbox и эффект, чтобы причина повторной попытки не создала ещё одну notification.

В inbox сохраняется ID и hash сериализованного контракта. При совпадении ID сверяю payload. Идентичный повтор остаётся одним эффектом; разный payload конфликтует и требует диагностики.

</details>

## Критерии хорошего ответа

<details>
<summary>Раскрыть критерии</summary>

- Окно потери при раннем ack
- Возможность повтора при позднем ack
- Стабильный ID и устойчивый inbox
- ID и проверка содержимого
- Идентичный повтор против конфликта

</details>

## Задача

Запустите `scripts/test_architecture_lab.sh -k "unknown_timeout or duplicate_message or consumer_process_restart"`. Выпишите состояние inbox/outbox до и после повтора. Покажите, какой случай возвращает конфликт, даже если id совпал.

Это локальное проектное упражнение с отдельной тестовой базой. Обычный Python Runner не запускает Docker и не оценивает текстовый ответ.

## Шпаргалка

Producer: business + outbox одним COMMIT. Relay: claim, отправка вне transaction, fenced ack. Consumer: inbox + effect одним COMMIT. Любая потеря ответа допускает повтор прежнего события. Между сервисами остаётся eventual consistency.

## Источники

- [PostgreSQL 17: transaction boundary](https://www.postgresql.org/docs/17/tutorial-transactions.html).
- [SQLAlchemy 2.0: transactions](https://docs.sqlalchemy.org/en/20/core/connections.html).

Секции первоисточников сверены 2026-11-16. Практика: PostgreSQL 17.11, SQLAlchemy 2.0.43, FastAPI 0.116.1; точные pins и ограничения находятся в project README. Название architecture pattern не выдаётся за измерение performance или production readiness.
