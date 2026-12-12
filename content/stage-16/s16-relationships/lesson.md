# Relationships

Вчера гость забронировал комнату 207. Администратор открывает карточку гостя и хочет увидеть список его броней. В таблице `guests` нет столбца «список». Откуда тогда у объекта `guest` берётся `bookings`?

## Учебные цели

- Свяжи две строки по ключу и проследи, как ORM собирает из них связанные объекты.
- Проверь, когда появляются обратная ссылка и числовой ключ.

## Теория

### Что это

В `bookings.guest_id` хранится номер гостя из `guests.id`. `ForeignKey` описывает эту ссылку между таблицами. `relationship()` даёт из Python доступ к связанным объектам. Для гостя это список, для брони — один гость.

### Как работает

`back_populates` указывает имя связи с другой стороны. Добавь бронь в список гостя — у неё тут же появится ссылка на этого гостя. Число `guest_id` можно записать лишь после того, как база выдаст гостю ключ. `flush()` отправляет ожидающие изменения в нужном порядке внутри текущей транзакции.

### Важный нюанс / ограничение

Пример показывает синхронизацию объектов. Для принудительной проверки внешних ключей в SQLite нужно включить `PRAGMA foreign_keys=ON` на каждом подключении. Само наличие отношения в Python этой проверки не гарантирует.

## Модель понимания

`guest.bookings.append(booking) → booking.guest указывает на guest → INSERT гостя → получен id → INSERT брони с guest_id`

Обратный путь при чтении в новой сессии — запрос вида `SELECT * FROM bookings WHERE guest_id = 1`. Если коллекцию ещё не загрузили, его может вызвать обычное чтение атрибута.

## Что нужно знать на Junior

### Обязательно

Внешний ключ описывает ссылку в таблице, а relationship задаёт доступ и синхронизацию объектов в ORM.

### Полезно

Чтение коллекции по первому обращению называется ленивой загрузкой. Для списка гостей она может породить много запросов. В 16.13 измерим их число.

## Примеры кода

Выполни отдельным файлом на Python 3.12 с SQLAlchemy 2.0.43. SQLite создаётся в памяти. Предскажи, что появится раньше — ссылка или число.

```python
from sqlalchemy import ForeignKey, create_engine, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship

class Base(DeclarativeBase):
    pass

class Guest(Base):
    __tablename__ = "guests"
    id: Mapped[int] = mapped_column(primary_key=True)
    bookings: Mapped[list["Booking"]] = relationship(back_populates="guest")

class Booking(Base):
    __tablename__ = "bookings"
    id: Mapped[int] = mapped_column(primary_key=True)
    room: Mapped[int]
    guest_id: Mapped[int] = mapped_column(ForeignKey("guests.id"))
    guest: Mapped[Guest] = relationship(back_populates="bookings")

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)
with Session(engine) as session:
    guest, booking = Guest(), Booking(room=207)
    guest.bookings.append(booking)
    print(booking.guest is guest, booking.guest_id)
    session.add(guest)
    session.flush()
    print(guest.id, booking.guest_id)
    print(session.execute(text("SELECT room, guest_id FROM bookings ORDER BY id")).all())
```

Сначала `True None`. После отправки SQL видим `1 1`, затем `[(207, 1)]`. Сессия включила в работу и связанную бронь благодаря стандартному правилу `save-update`. Обе строки видны в текущей транзакции. В примере мы закрываем сессию без фиксации.

## Типичные ошибки

Предполагать, что SQLAlchemy прочёл всю коллекцию в момент получения родителя. Проверь число запросов при обращении.

## Практика

Один гость бронирует ещё и комнату 308 для семьи. Добавь вторую бронь до `session.add`. Предскажи число строк в обеих таблицах и результат последнего запроса.

<details>
<summary>Подсказка</summary>

Обе брони должны ссылаться на тот же экземпляр `Guest`.

</details>

<details>
<summary>Вторая подсказка</summary>

Коллекция уже хранит первую бронь. Как расширить список, сохранив имеющийся объект?

</details>

<details>
<summary>Сверить результат</summary>

`guest.bookings.append(Booking(room=308))` добавит ещё одну зависимую строку. Гость один, броней две, в результате `[(207, 1), (308, 1)]`. Повторяется внешний ключ, а у каждой брони свой первичный ключ.

</details>

## Вопросы с собеседований

1. Чем relationship отличается от внешнего ключа?
2. Когда обращение к коллекции приводит к SQL?

## Хорошие ответы

<details>
<summary>Сверить формулировки</summary>

**Чем relationship отличается от внешнего ключа?**

Внешний ключ описывает ссылку в таблице, а relationship задаёт доступ и синхронизацию объектов в ORM.

**Когда обращение к коллекции приводит к SQL?**

При ленивой загрузке не загруженной ранее коллекции у объекта, связанного с открытой сессией.

</details>

## Критерии хорошего ответа

Покажи, где хранится число, где ссылка на объект и в какой момент возникает SQL.

## Задача

Самопроверка без Check. Выполни вариацию с двумя комнатами и объясни своими словами, как получить список броней гостя, если убрать удобный атрибут коллекции и оставить в базе внешний ключ.

## Шпаргалка

### Краткий конспект

- `ForeignKey` связывает строки. `relationship` связывает объекты. `back_populates` синхронизирует обе стороны.
- Выбирай стратегию загрузки по фактическим полям ответа.

## Источники

- [SQLAlchemy 2.0 — Basic Relationship Patterns](https://docs.sqlalchemy.org/en/20/orm/basic_relationships.html)
- [SQLAlchemy 2.0 — SQLite Foreign Key Support](https://docs.sqlalchemy.org/en/20/dialects/sqlite.html#foreign-key-support)
