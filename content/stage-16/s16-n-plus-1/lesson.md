# N+1

Для одного гостя экран бронирований открывается быстро. При выводе списка гостей задержка растёт, хотя в обработчике виден только один `select`. Посчитаем, сколько обращений к БД добавляет сборка ответа.

## Учебные цели

- Измерь число SQL-запросов от первой загрузки до последнего поля ответа.
- Сохрани пустые коллекции и сравни результат двух способов чтения.

## Теория

### Что это

N+1 — один запрос для списка родительских объектов и до одного ленивого чтения связи на каждого родителя, к которому обращается код.

### Как работает

Загрузи N родителей из новой сессии, затем прочитай нужное поле у каждого. Счётчик SQL включает обе фазы. Если приложению нужны коллекции, `selectinload` часто читает их по списку идентификаторов. Для счётчика или одного поля вместо объектов можно взять агрегат и явную проекцию.

### Важный нюанс / ограничение

Индекс ускоряет отдельный запрос, но не сокращает число обращений. Результат зависит от числа родителей, ранее загруженных связей и выбранных полей. Измеряй управляющий кейс в чистой сессии.

## Модель понимания

| Шаг | Ленивая загрузка | Заранее через `selectinload` |
| --- | --- | --- |
| Гости 1 и 2 | `SELECT ... FROM guests` | Тот же список |
| Брони | Отдельные запросы с `guest_id = 1` и `guest_id = 2` | Один запрос с `guest_id IN (1, 2)` |
| Длина каждого списка | `[2, 0]` | `[2, 0]` |

Чтобы узнать об отсутствии броней у второго гостя, базе тоже нужно проверить его ключ. В 16.14 разберём, почему для больших списков второй запрос иногда разбивается на несколько.

## Что нужно знать на Junior

### Обязательно

Посчитать SELECT от чтения списка до обращения к каждой связанной коллекции в новой сессии.

### Полезно

Агрегат в SQL может дать количества за один запрос без создания ORM-объектов коллекции.

## Примеры кода

Запусти локально в Python 3.12 с SQLAlchemy 2.0.43 и SQLite в памяти. Обработчик события `before_cursor_execute` отмечает команды перед отправкой в БД. Включим его после подготовки данных.

```python
from sqlalchemy import ForeignKey, create_engine, event, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, selectinload

class Base(DeclarativeBase):
    pass

class Guest(Base):
    __tablename__ = "guests"
    id: Mapped[int] = mapped_column(primary_key=True)
    bookings: Mapped[list["Booking"]] = relationship()

class Booking(Base):
    __tablename__ = "bookings"
    id: Mapped[int] = mapped_column(primary_key=True)
    guest_id: Mapped[int] = mapped_column(ForeignKey("guests.id"))
    room: Mapped[int]

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)
with Session(engine) as session, session.begin():
    family = Guest(id=1, bookings=[Booking(room=207), Booking(room=308)])
    session.add_all([family, Guest(id=2)])

statements = []
@event.listens_for(engine, "before_cursor_execute")
def count_selects(conn, cursor, statement, parameters, context, executemany):
    if statement.startswith("SELECT"):
        statements.append(statement)

query = select(Guest).order_by(Guest.id)
for statement in [query, query.options(selectinload(Guest.bookings))]:
    statements.clear()
    with Session(engine) as session:
        guests = session.scalars(statement).all()
        counts = [len(guest.bookings) for guest in guests]
        print(counts, len(statements))
```

Вывод `[2, 0] 3` и `[2, 0] 2`. В первом проходе обе дополнительные команды запускает строка с `len(guest.bookings)`. Во втором к этому месту данные уже загружены. Свежая сессия в каждой итерации исключает повторное использование ранее прочитанной коллекции.

## Типичные ошибки

Проверять только код основного SELECT или только пример с одним родителем.

## Практика

Добавь `Guest(id=3)` без броней. Предскажи обе строки вывода. Затем ограничь основной запрос вызовом `.limit(1)`. Почему тест с одним гостем может пропустить проблему?

<details>
<summary>Подсказка</summary>

Сосчитай родительские строки, включая гостей без броней.

</details>

<details>
<summary>Вторая подсказка</summary>

Вычисли отдельно число запросов до и после строки с `counts`.

</details>

<details>
<summary>Сверить результат</summary>

Три гостя дают `[2, 0, 0] 4` и `[2, 0, 0] 2`. С ограничением оба раза получится `[2] 2`. Для одной коллекции запрос по одному ключу и запрос по списку из одного ключа стоят по одному обращению.

</details>

## Вопросы с собеседований

1. Как доказать N+1?
2. Что выбрать, если нужны только количества?

## Хорошие ответы

<details>
<summary>Сверить формулировки</summary>

**Как доказать N+1?**

Посчитать SELECT от чтения списка до обращения к каждой связанной коллекции в новой сессии.

**Что выбрать, если нужны только количества?**

Агрегат в SQL может дать количества за один запрос без создания ORM-объектов коллекции.

</details>

## Критерии хорошего ответа

Назови N, укажи вызывающую SQL строку и сравни число запросов на нескольких размерах списка при одинаковом содержимом ответа.

## Задача

В `main.py` реализуй `users_with_roles(User)`. Верни выражение `select(User)` с `selectinload(User.roles)` и сортировкой по `User.id`. Например, при чтении двух пользователей и их ролей в учебной БД ожидаются один SELECT пользователей и один SELECT связанных ролей.

## Шпаргалка

### Краткий конспект

- Считай полный путь данных до JSON, включая отложенные запросы.
- Сохрани результат сравнения и число запросов при разных N.

## Источники

- [SQLAlchemy 2.0 — Relationship Loading Techniques](https://docs.sqlalchemy.org/en/20/orm/queryguide/relationships.html)
