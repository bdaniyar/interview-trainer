# `joinedload`

Каждой карточке в списке нужно имя одной доски. ORM может загрузить это отношение тем же SQL. Для обратной связи к коллекции приходится учитывать повторяющиеся строки.

## Учебные цели

- Проверь на примере свой ответ на вопрос «Когда нужен Result.unique с joinedload?».
- Примени механизм к задаче из практики и объясни ограничение.

## Теория

### Что это

`joinedload` добавляет соединение для загрузки ORM-атрибута в текущем SELECT. Обычная настройка использует LEFT OUTER JOIN и сохраняет состав основного результата.

### Как работает

У одной карточки не больше одной доски, поэтому при загрузке скалярного отношения строки не размножаются по этой связи. При загрузке коллекции одна строка родителя встречается столько раз, сколько подходит дочерних строк. Для результата ORM с joinedload коллекции вызови `unique()` перед сбором объектов.

### Важный нюанс / ограничение

Соединение `joinedload` предназначено для заполнения отношения. Чтобы фильтровать или сортировать по связанной таблице, задай обычный JOIN в основном запросе. Для широких коллекций оцени передачу повторённых данных родителя и рассмотри selectinload.

## Модель понимания

Разделяй число строк SQL и число объектов, которые выдаёт ORM.

## Что нужно знать на Junior

### Обязательно

При joinedload коллекции, когда SQL повторяет родителя по дочерним строкам и ORM выдаёт уникальных родителей.

### Полезно

На одну строку основного результата приходится не больше одного объекта этой связи, поэтому его загрузка не размножает строки.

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


with Session(engine) as session:
    cards = session.scalars(select(Card).options(joinedload(Card.board)).order_by(Card.id)).all()
    print([card.board.name for card in cards])
    boards = session.scalars(select(Board).options(joinedload(Board.cards)).order_by(Board.id)).unique().all()
    print([(board.name, len(board.cards)) for board in boards])
```

В первой выдаче `['ready', 'ready']` для двух карточек. Во второй получаем `[('ready', 2), ('empty', 0)]`. Unique сводит повторяющиеся строки к уникальным ORM-родителям в выдаче.

## Типичные ошибки

Воспринимать joinedload коллекции как обычный список родителей без unique.

## Практика

У 10 записей по 100 связанных элементов. Что потенциально изменится в SQL-строках и наборе ORM-родителей, если применить joinedload коллекции?

<details>
<summary>Подсказка</summary>

Сначала посчитай пары «родитель + элемент», затем число разных родительских ключей.

</details>

<details>
<summary>Сверить результат</summary>

БД может вернуть 1000 строк. После unique останутся 10 родителей с коллекциями. При больших объёмах сравни с несколькими запросами через selectinload.

</details>

## Вопросы с собеседований

1. Когда нужен Result.unique с joinedload?
2. Чем отличается скалярное отношение?

## Хорошие ответы

<details>
<summary>Сверить формулировки</summary>

**Когда нужен Result.unique с joinedload?**

При joinedload коллекции, когда SQL повторяет родителя по дочерним строкам и ORM выдаёт уникальных родителей.

**Чем отличается скалярное отношение?**

На одну строку основного результата приходится не больше одного объекта этой связи, поэтому его загрузка не размножает строки.

</details>

## Критерии хорошего ответа

Назови исходное состояние, объясни следующий шаг и опиши наблюдаемый результат для примера этого урока. Укажи, при каком изменении входа или контекста результат будет другим.

## Задача

В `main.py` реализуй `orders_with_user(Order)`. Верни выражение с `select(Order)`, `joinedload(Order.user)` и сортировкой по `Order.id`. Например, заказ 7 отдаёт объект Order с уже загруженным скалярным атрибутом user.

## Шпаргалка

### Краткий конспект

- Разделяй число строк SQL и число объектов, которые выдаёт ORM.
- Если связь нужна для фильтра, опиши JOIN в основном выражении.

## Источники

- [SQLAlchemy 2.0 — Joined Eager Loading](https://docs.sqlalchemy.org/en/20/orm/queryguide/relationships.html#joined-eager-loading)
