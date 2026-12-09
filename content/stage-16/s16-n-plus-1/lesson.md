# N+1

API открывает список досок одним запросом. Когда формируется JSON с карточками, журнал показывает дополнительный SELECT на каждую доску. Измерим, какой шаг создаёт лишние обращения.

## Учебные цели

- Проверь на примере свой ответ на вопрос «Как доказать N+1?».
- Примени механизм к задаче из практики и объясни ограничение.

## Теория

### Что это

N+1 — один запрос для списка родительских объектов и до одного ленивого чтения связи на каждого родителя, к которому обращается код.

### Как работает

Загрузи N родителей из новой сессии, затем прочитай нужное поле у каждого. Счётчик SQL включает обе фазы. Если приложению нужны коллекции, `selectinload` часто читает их по списку идентификаторов. Для счётчика или одного поля вместо объектов можно взять агрегат и явную проекцию.

### Важный нюанс / ограничение

Индекс ускоряет отдельный запрос, но не сокращает число обращений. Результат зависит от числа родителей, ранее загруженных связей и выбранных полей. Измеряй управляющий кейс в чистой сессии.

## Модель понимания

Считай полный путь данных до JSON, включая отложенные запросы.

## Что нужно знать на Junior

### Обязательно

Посчитать SELECT от чтения списка до обращения к каждой связанной коллекции в новой сессии.

### Полезно

Агрегат в SQL может дать количества за один запрос без создания ORM-объектов коллекции.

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
    parents = session.scalars(select(Board).order_by(Board.id)).all()
    print([len(board.cards) for board in parents], len(statements))
statements.clear()
with Session(engine) as session:
    query = select(Board).options(selectinload(Board.cards)).order_by(Board.id)
    parents = session.scalars(query).all()
    print([len(board.cards) for board in parents], len(statements))
```

Коллекции в обоих случаях дают `[2, 0]`. Для двух досок исходный путь делает три SELECT, а загрузка по списку id — два.

## Типичные ошибки

Проверять только код основного SELECT или только пример с одним родителем.

## Практика

Почему число запросов при `N=1` мало говорит о масштабировании? Какой размер выборки и какие поля ты добавишь в проверку?

<details>
<summary>Подсказка</summary>

Сначала сравни формулы для одной и нескольких досок. Проверь именно обращение к коллекции.

</details>

<details>
<summary>Сверить результат</summary>

При одном родителе обе стратегии могут сделать два запроса. Проверь несколько родительских строк в новой сессии и включи в измерение чтение всех коллекций.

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

Назови исходное состояние, объясни следующий шаг и опиши наблюдаемый результат для примера этого урока. Укажи, при каком изменении входа или контекста результат будет другим.

## Задача

В `main.py` реализуй `users_with_roles(User)`. Верни выражение `select(User)` с `selectinload(User.roles)` и сортировкой по `User.id`. Например, при чтении двух пользователей и их ролей в учебной БД ожидаются один SELECT пользователей и один SELECT связанных ролей.

## Шпаргалка

### Краткий конспект

- Считай полный путь данных до JSON, включая отложенные запросы.
- Сохрани результат сравнения и число запросов при разных N.

## Источники

- [SQLAlchemy 2.0 — Relationship Loading Techniques](https://docs.sqlalchemy.org/en/20/orm/queryguide/relationships.html)
