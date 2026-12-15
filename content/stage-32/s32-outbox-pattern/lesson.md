# Outbox pattern

## Учебные цели

- Проследить разрыв двойной записи и закрыть его одной записью намерения в транзакции.
- Объяснить, где возможен повтор и как проверять эффект потребителя.

## Теория

### Что это

Пользователь создал заявку, после чего понадобится уведомление. Если API сначала сохранит заявку и отдельно опубликует сообщение, процесс может упасть между двумя действиями. Если поменять порядок, получатель может обработать событие ещё до фиксации заявки или после её отката.

### Как работает

1. Запиши бизнес-строку и событие outbox с event ID в одной локальной транзакции. При rollback обе записи исчезают. После коммита событие остаётся в источнике вне памяти API-процесса.
2. Relay забирает готовое событие и отправляет по выбранному транспорту. После подтверждения доставки отмечает событие обработанным. Учитывай ограниченный повтор, состояние окончательного отказа и наблюдение за возрастом очереди.
3. Если получатель применил эффект, а ответ или отметка потерялись, отправка может повториться с тем же event ID. Потребитель может записать ID в таблицу dedup и применить локальный эффект в одной транзакции. Для стороннего API нужна его idempotency поддержка или reconciliation по внешнему статусу.
4. Проверяй отказ до коммита, отказ между коммитом и отправкой, повтор после неизвестного результата. Это разные наблюдаемые состояния.

### Важный нюанс / ограничение

Паттерн защищает атомарность локальной записи намерения. Он не превращает два хранилища в одну транзакцию и не обещает exactly-once доставку. При лимите попыток отказ должен оставаться видимым и восстанавливаемым по принятой политике.

## Модель понимания

Заявка и необходимость отправить уведомление появляются вместе. Отдельная попытка доставить уже зафиксированное намерение может не завершиться. Повторяем попытку, сохраняя один ID.

## Что нужно знать на Junior

- Общая транзакция для бизнес-изменения и outbox.
- Повтор после потери подтверждения.
- Идемпотентный локальный эффект потребителя и отдельная граница внешних действий.

## Примеры кода

Вспомни, что исключение на выходе из `with db` откатывает транзакцию SQLite. До **Run** запиши число заказов и уведомлений после отката заказа 1 и двух доставок события заказа 2.

SQLite показывает rollback обеих строк и сохранение готового намерения. Реальные HTTP и сбой процесса есть в Architecture Lab.

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
    CREATE TABLE orders(id INTEGER PRIMARY KEY);
    CREATE TABLE outbox(event_id TEXT PRIMARY KEY, order_id INTEGER);
    CREATE TABLE inbox(event_id TEXT PRIMARY KEY);
    CREATE TABLE notifications(event_id TEXT PRIMARY KEY);
""")

def place(order_id: int, *, rollback: bool = False) -> None:
    with db:
        db.execute("INSERT INTO orders VALUES (?)", (order_id,))
        db.execute("INSERT INTO outbox VALUES (?, ?)", (f"created-{order_id}", order_id))
        if rollback:
            raise ValueError("Проверка отката")

def receive(event_id: str, *, interrupt: bool = False) -> None:
    with db:
        inserted = db.execute("INSERT OR IGNORE INTO inbox VALUES (?)", (event_id,))
        if inserted.rowcount:
            if interrupt:
                raise RuntimeError("Сбой перед созданием уведомления")
            db.execute("INSERT INTO notifications VALUES (?)", (event_id,))

try:
    place(1, rollback=True)
except ValueError:
    pass
assert db.execute("SELECT * FROM orders").fetchall() == []
assert db.execute("SELECT * FROM outbox").fetchall() == []
place(2)
event_id, = db.execute("SELECT event_id FROM outbox").fetchone()
receive(event_id)
receive(event_id)
assert db.execute("SELECT event_id FROM notifications").fetchall() == [("created-2",)]
print(event_id, db.execute("SELECT COUNT(*) FROM notifications").fetchone()[0])
```

## Типичные ошибки

- Создать outbox запись после коммита отдельной транзакцией и оставить окно сбоя.
- Отметить сообщение отправленным до подтверждения транспорта.
- Дедуплицировать только в памяти получателя.

## Практика

У заказа 2 есть событие `created-2`. Перед первым обычным вызовом `receive(event_id)` вставь этот сбой. Предскажи размеры `inbox` и `notifications` сразу после сбоя и после двух обычных доставок. Почему важно ловить ошибку снаружи транзакции?

```python
try:
    receive(event_id, interrupt=True)
except RuntimeError:
    print(db.execute("SELECT COUNT(*) FROM inbox").fetchone()[0])
    print(db.execute("SELECT COUNT(*) FROM notifications").fetchone()[0])
```

<details>
<summary>Подсказка</summary>

Найди первую вставку и проверь, какое исключение дошло до выхода из `with db`.

</details>

<details>
<summary>Сверка рассуждения</summary>

Сразу после ошибки обе таблицы пусты. Затем в каждой ровно одна строка. Если видишь ID без уведомления, проверь, не перехватил ли исключение внутри транзакции. Тогда мог сохраниться только ID и повтор был бы ошибочно пропущен. При потере ответа после успешного коммита всё наоборот — сохранены уже обе строки.

</details>

## Вопросы с собеседований

1. Как outbox закрывает разрыв между записью заказа и публикацией?
2. Почему outbox не гарантирует exactly-once у получателя?

## Хорошие ответы

Коммичу заказ и outbox вместе. Если API упадёт после коммита, отдельный relay прочитает готовое событие. Если транзакция откатилась, события нет. Публикация и накопление попыток остаются отдельным шагом.

Relay повторит тот же event ID после неопределённого исхода. Получатель может атомарно записать inbox и локальный эффект. Для стороннего сервиса проверяю idempotency key или возможность сверки состояния.

## Критерии хорошего ответа

- Одна транзакция записи
- Relay восстанавливает отправку
- Rollback бизнеса и намерения
- Неопределённый результат доставки
- Стабильный ID и дедуплицируемый эффект
- Граница внешнего сервиса

## Задача

Выполни `scripts/test_architecture_lab.sh -k "producer_rollback or producer_process_crash or unknown_timeout"` на одноразовом окружении проекта. Для каждого теста подпиши, что уже находится в БД, что может повториться и какое условие проверяется.

## Шпаргалка

- Outbox связывает решение и намерение в одной транзакции.
- Relay восстанавливается после сбоя, а получатель учитывает повтор.
- Exactly-once нельзя заявлять для внешнего эффекта без отдельного протокола.

## Источники

- [Pythoria: Architecture Lab](../../../projects/architecture_lab/README.md)
- [PostgreSQL 17: Transactions](https://www.postgresql.org/docs/17/tutorial-transactions.html)
- [AWS: Transactional outbox pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)
