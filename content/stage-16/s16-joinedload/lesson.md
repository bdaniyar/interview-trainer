# `joinedload`

Каждой карточке в списке нужно имя одной доски. ORM может загрузить это отношение тем же SQL. Для обратной связи к коллекции приходится учитывать повторяющиеся строки.

## Учебные цели

- Сравни число SQL-строк для загрузки коллекции и одной ссылки.
- Объясни, когда SQLAlchemy потребует `unique()` перед сбором результата.

## Теория

### Что это

`joinedload` добавляет соединение для загрузки ORM-атрибута в текущем SELECT. Обычная настройка использует LEFT OUTER JOIN и сохраняет состав основного результата.

### Как работает

У одной карточки не больше одной доски, поэтому при загрузке скалярного отношения строки не размножаются по этой связи. При загрузке коллекции каждому дочернему объекту соответствует строка с данными родителя. Для пустой коллекции LEFT JOIN оставит одну строку с NULL в дочерних полях. Для результата ORM с joinedload коллекции вызови `unique()` перед сбором объектов.

### Важный нюанс / ограничение

Соединение `joinedload` предназначено для заполнения отношения. Чтобы фильтровать или сортировать по связанной таблице, задай обычный JOIN в основном запросе. Для широких коллекций оцени передачу повторённых данных родителя и рассмотри selectinload.

## Модель понимания

| Запрашиваем | Получаем по SQL | Собираем для ответа |
| --- | --- | --- |
| Карточки с одной доской у каждой | 2 строки, доска ready встречается дважды | 2 карточки |
| Доски с коллекцией карточек | 3 строки, включая пустую доску | 2 доски и их списки |

`unique()` устраняет повторы в ORM-результате. Сама база по-прежнему передаёт все три строки.

## Что нужно знать на Junior

### Обязательно

При joinedload коллекции нужно вызвать unique() перед сбором результата. Иначе SQLAlchemy 2.0 поднимет InvalidRequestError.

### Полезно

Скалярная связь ведёт максимум к одному объекту. Сама по себе её загрузка через joinedload не требует unique().

## Примеры кода

Выполни локально (Python 3.12, SQLAlchemy 2.0.43, SQLite в памяти). Обрати внимание на направление связи в каждом запросе.

```python
from sqlalchemy import ForeignKey, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, joinedload, mapped_column, relationship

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

Убери `.unique()` только из второй выборки. При попытке собрать результат `.all()` получишь `InvalidRequestError`. SQLAlchemy требует явного решения о повторениях, чтобы число ORM-объектов не менялось незаметно для вызывающего кода.

## Практика

У 10 записей по 100 связанных элементов. Что потенциально изменится в SQL-строках и наборе ORM-родителей, если применить joinedload коллекции?

<details>
<summary>Подсказка</summary>

Сначала посчитай пары «родитель + элемент», затем число разных родительских ключей.

</details>

<details>
<summary>Вторая подсказка</summary>

Каждый из 100 элементов одного родителя образует отдельную пару. Что повторяется во всех этих строках?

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

При joinedload коллекции нужно вызвать unique() перед сбором результата. Иначе SQLAlchemy 2.0 поднимет InvalidRequestError.

**Чем отличается скалярное отношение?**

Скалярная связь ведёт максимум к одному объекту. Сама по себе её загрузка через joinedload не требует unique().

</details>

## Критерии хорошего ответа

У двух карточек одна доска. Поясни, что повторится в SQL при выборе досок и при выборе карточек. Объясни своими словами, почему `unique()` не уменьшает трафик БД.

## Задача

В `main.py` реализуй `orders_with_user(Order)`. Верни выражение с `select(Order)`, `joinedload(Order.user)` и сортировкой по `Order.id`. Например, заказ 7 отдаёт объект Order с уже загруженным скалярным атрибутом user.

## Шпаргалка

### Краткий конспект

- Разделяй число строк SQL и число объектов, которые выдаёт ORM.
- Если связь нужна для фильтра, опиши JOIN в основном выражении.

## Источники

- [SQLAlchemy 2.0 — Joined Eager Loading](https://docs.sqlalchemy.org/en/20/orm/queryguide/relationships.html#joined-eager-loading)
