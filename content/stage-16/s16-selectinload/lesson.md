# `selectinload`

Странице нужны все карточки показанных досок. Вместо запроса на каждую доску можно выбрать связанные строки по списку ключей.

## Учебные цели

- Свяжи ключи из первого результата с условием IN второго запроса.
- Различи выборку без досок и доску без карточек.

## Теория

### Что это

`selectinload` сначала выполняет основной запрос, затем догружает связанные строки пачкой по ключам. В простом отношении «один ко многим» вторичный запрос фильтрует внешний ключ через IN.

### Как работает

Родители остаются в своём порядке и количестве. После дочернего запроса ORM прикрепляет карточки к соответствующим коллекциям. У родителя без карточек коллекция остаётся пустой. Большой набор ключей может быть разбит на несколько запросов.

### Важный нюанс / ограничение

Для составного первичного ключа нужна поддержка кортежей в IN у выбранной БД. Для результата с небольшой одиночной связью JOIN иногда дешевле; для крупной коллекции сравни число обращений и объём строк.

## Модель понимания

Сначала получим ключи досок `[1, 2]`. Второй запрос с условием `WHERE board_id IN (1, 2)` вернёт две карточки доски 1. ORM распределит их по ключам. У доски 2 останется пустой список. Та же схема загружает все брони для выбранной страницы гостей.

## Что нужно знать на Junior

### Обязательно

Выбирает родителей, затем читает связанные строки пачкой по их ключам и распределяет по коллекциям.

### Полезно

Два для обычного небольшого непустого набора и одной связи. Пустой список родителей или несколько пачек меняют число.

## Примеры кода

Выполни на Python 3.12 с SQLAlchemy 2.0.43 и SQLite в памяти. Как в 16.13, начинаем считать SELECT только после подготовки данных.

```python
from sqlalchemy import ForeignKey, String, create_engine, event, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, selectinload

class Base(DeclarativeBase):
    pass

class Board(Base):
    __tablename__ = "boards"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(30))
    cards: Mapped[list["Card"]] = relationship(back_populates="board")

class Card(Base):
    __tablename__ = "cards"
    id: Mapped[int] = mapped_column(primary_key=True)
    board_id: Mapped[int] = mapped_column(ForeignKey("boards.id"))
    board: Mapped[Board] = relationship(back_populates="cards")

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)
with Session(engine) as session, session.begin():
    session.add_all([Board(name="ready", cards=[Card(), Card()]), Board(name="empty")])

statements = []
@event.listens_for(engine, "before_cursor_execute")
def count_selects(conn, cursor, statement, parameters, context, executemany):
    if statement.startswith("SELECT"):
        statements.append(statement)
with Session(engine) as session:
    query = select(Board).options(selectinload(Board.cards)).order_by(Board.id)
    parents = session.scalars(query).all()
    print([len(board.cards) for board in parents], len(statements))
    print(any(" IN " in sql for sql in statements[1:]))
```

Получаем `[2, 0] 2` и `True`. Два SELECT относятся к разным таблицам, второй содержит IN. Связь заполнена до чтения `board.cards`.

## Типичные ошибки

Обещать фиксированные два SELECT для любых объёмов и графов отношений.

## Практика

У доски `ready` две карточки, у `empty` ни одной, доски `missing` нет. В «Обучении» открой «Примеры кода». Перед строкой с `parents` добавь `query = query.where(Board.name == "missing")`. Затем замени имя на `"empty"`. Сравни число запросов и длины коллекций.

<details>
<summary>Подсказка</summary>

Посмотри, из чего собирается список ключей для вторичного запроса.

</details>

<details>
<summary>Вторая подсказка</summary>

В одном случае список ключей пуст, во втором он содержит ключ 2.

</details>

<details>
<summary>Сверить результат</summary>

Для `missing` получишь `[] 1` и `False` — нет ключей для второго SELECT. Для `empty` получишь `[0] 2` и `True`. Нашли одну доску, а затем выяснили, что у неё нет карточек.

</details>

**Что отличает две стратегии?** Верни обе доски без фильтра. В импорте и в `options` замени `selectinload` на `subqueryload`. Этот загрузчик использует исходный запрос как подзапрос для выбора ключей. До запуска предскажи, изменятся ли длины списков, число запросов и проверка на `IN`. Затем добавь в конец `print(statements[1])` и сравни запросы.

<details>
<summary>Сравнить вторые SELECT</summary>

Обе стратегии дают `[2, 0] 2`, но с `subqueryload` вторая строка станет `False`. Здесь `selectinload` передаёт уже известные ключи досок через `IN`. При `subqueryload` карточки соединяются с подзапросом по доскам. Одного счётчика SQL для различения этих вариантов недостаточно.

</details>

## Вопросы с собеседований

1. Как selectinload загружает коллекцию?
2. Всегда ли это два запроса?

## Хорошие ответы

<details>
<summary>Сверить формулировки</summary>

**Как selectinload загружает коллекцию?**

Выбирает родителей, затем читает связанные строки пачкой по их ключам и распределяет по коллекциям.

**Всегда ли это два запроса?**

Два для обычного небольшого непустого набора и одной связи. Пустой список родителей или несколько пачек меняют число.

</details>

## Критерии хорошего ответа

Объясни своими словами, какие значения попадут в IN и почему второму запросу иногда нечего делать.

## Задача

В `main.py` реализуй `projects_with_tasks(Project)`. Верни выражение `select(Project)` с `selectinload(Project.tasks)` и сортировкой по `Project.id`. Например, проект без задач остаётся в результате и получает пустой список задач после выполнения.

## Шпаргалка

### Краткий конспект

- Прочитай родителей, собери их ключи, затем сопоставь дочерние строки по внешнему ключу.
- Проверь форму IN для конкретного диалекта и ключа.

## Источники

- [SQLAlchemy 2.0 — Select IN loading](https://docs.sqlalchemy.org/en/20/orm/queryguide/relationships.html#select-in-loading)
- [SQLAlchemy 2.0 — Subquery eager loading](https://docs.sqlalchemy.org/en/20/orm/queryguide/relationships.html#subquery-eager-loading)
