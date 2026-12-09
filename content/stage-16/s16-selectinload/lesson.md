# `selectinload`

Странице нужны все карточки показанных досок. Вместо запроса на каждую доску можно выбрать связанные строки по списку ключей.

## Учебные цели

- Проверь на примере свой ответ на вопрос «Как selectinload загружает коллекцию?».
- Примени механизм к задаче из практики и объясни ограничение.

## Теория

### Что это

`selectinload` сначала выполняет основной запрос, затем догружает связанные строки пачкой по ключам. В простом отношении «один ко многим» вторичный запрос фильтрует внешний ключ через IN.

### Как работает

Родители остаются в своём порядке и количестве. После дочернего запроса ORM прикрепляет карточки к соответствующим коллекциям. У родителя без карточек коллекция остаётся пустой. Большой набор ключей может быть разбит на несколько запросов.

### Важный нюанс / ограничение

Для составного первичного ключа нужна поддержка кортежей в IN у выбранной БД. Для результата с небольшой одиночной связью JOIN иногда дешевле; для крупной коллекции сравни число обращений и объём строк.

## Модель понимания

Прочитай родителей, собери их ключи, затем сопоставь дочерние строки по внешнему ключу.

## Что нужно знать на Junior

### Обязательно

Выбирает родителей, затем читает связанные строки пачкой по их ключам и распределяет по коллекциям.

### Полезно

Два для обычного небольшого непустого набора и одной связи. Пустой список родителей или несколько пачек меняют число.

## Примеры кода

```python
from sqlalchemy import ForeignKey, String, create_engine, event, inspect, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, joinedload, mapped_column, relationship, selectinload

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
    parents = session.scalars(select(Board).options(selectinload(Board.cards)).order_by(Board.id)).all()
    print([len(board.cards) for board in parents], len(statements))
    print(" IN " in statements[1])
```

Получаем `[2, 0] 2` и `True`. Два SELECT относятся к разным таблицам, второй содержит IN. Связь заполнена до чтения `board.cards`.

## Типичные ошибки

Обещать фиксированные два SELECT для любых объёмов и графов отношений.

## Практика

Добавь к запросу досок условие `Board.name == "missing"`. Нужно ли читать карточки, если основной запрос не вернул ни одной доски? Что проверишь в журнале SQL?

<details>
<summary>Подсказка</summary>

Посмотри, из чего собирается список ключей для вторичного запроса.

</details>

<details>
<summary>Сверить результат</summary>

Ключей нет, поэтому выборка связей не нужна. Ожидается только основной запрос; для проверки измени фильтр на заведомо отсутствующее имя.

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

Назови исходное состояние, объясни следующий шаг и опиши наблюдаемый результат для примера этого урока. Укажи, при каком изменении входа или контекста результат будет другим.

## Задача

В `main.py` реализуй `projects_with_tasks(Project)`. Верни выражение `select(Project)` с `selectinload(Project.tasks)` и сортировкой по `Project.id`. Например, проект без задач остаётся в результате и получает пустой список задач после выполнения.

## Шпаргалка

### Краткий конспект

- Прочитай родителей, собери их ключи, затем сопоставь дочерние строки по внешнему ключу.
- Проверь форму IN для конкретного диалекта и ключа.

## Источники

- [SQLAlchemy 2.0 — Select IN loading](https://docs.sqlalchemy.org/en/20/orm/queryguide/relationships.html#select-in-loading)
