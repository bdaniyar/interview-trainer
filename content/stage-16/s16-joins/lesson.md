# Joins

Службе нужны карточки из конкретной доски. Соединение связывает две таблицы для фильтра и определяет, какие строки останутся в результате.

## Учебные цели

- Предскажи, куда исчезнет доска без карточек при внутреннем соединении.
- Свяжи пары строк с видом результата и проверь порядок.

## Теория

### Что это

`select(Card).join(Board)` строит SQL JOIN, а `select(Card.id, Board.name)` явно задаёт значения, которые нужно выбрать из соединённых строк.

### Как работает

SQLAlchemy может вывести условие соединения по одному однозначному внешнему ключу. Чтобы показать вариант явно, передай `Card.board` в `join()` либо опиши условие ON. Обычный внутренний JOIN исключает строки без пары. LEFT OUTER JOIN сохраняет строки левой стороны.

### Важный нюанс / ограничение

При связи «один ко многим» один родитель может повториться в нескольких SQL-строках. Обычный JOIN сам по себе не означает, что ORM считает коллекцию загруженной. Для загрузки связи выбери отдельную стратегию.

## Модель понимания

| До соединения | `JOIN` | `LEFT OUTER JOIN` |
| --- | --- | --- |
| ready с карточками 1 и 2 | (ready, 1), (ready, 2) | (ready, 1), (ready, 2) |
| empty без карточек | Нет строки | (empty, NULL) |

Условие `boards.id = cards.board_id` описывает, какие строки образуют пару. От вида соединения зависит судьба доски, у которой нет ни одной пары.

## Что нужно знать на Junior

### Обязательно

Когда связь однозначна по внешнему ключу или передана через relationship. При неоднозначности задают нужный путь или ON.

### Полезно

JOIN задаёт строки результата и условия. Способ заполнения ORM-атрибута выбирается отдельно.

## Примеры кода

Сравни оба списка в отдельном файле (Python 3.12, SQLAlchemy 2.0.43, SQLite в памяти). Вызов `join(Board.cards)` берёт путь из уже описанного отношения.

```python
from sqlalchemy import ForeignKey, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship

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
    inner = select(Board.name, Card.id).join(Board.cards).order_by(Board.id, Card.id)
    outer = select(Board.name, Card.id).outerjoin(Board.cards).order_by(Board.id, Card.id)
    print(session.execute(inner).all())
    print(session.execute(outer).all())
```

Во внутреннем соединении две строки с доской `ready`. Во внешнем появляется третья строка `('empty', None)`: у доски нет карточек, но строка слева сохранена.

## Типичные ошибки

Читать один объект на родителя после JOIN с коллекцией, не проверив кратность строк.

## Практика

Как получить все доски и количество их карточек, включая доски с нулём? Какие строки должен сохранить JOIN?

<details>
<summary>Подсказка</summary>

Подумай, что будет с пустой доской при JOIN и что считается при COUNT столбца.

</details>

<details>
<summary>Вторая подсказка</summary>

В строке `(empty, NULL)` посчитай сначала все строки с помощью `COUNT(*)`, затем только заполненные ключи карточек.

</details>

<details>
<summary>Сверить результат</summary>

Используй LEFT OUTER JOIN и `func.count(Card.id)` из `sqlalchemy` с группировкой по ключу и имени доски. Получишь `[('ready', 2), ('empty', 0)]` при сортировке по ключу доски. COUNT столбца пропускает NULL. `COUNT(*)` посчитал бы и строку пустой доски.

</details>

## Вопросы с собеседований

1. Когда ORM выводит условие JOIN?
2. Чем JOIN отличается от загрузки отношения?

## Хорошие ответы

<details>
<summary>Сверить формулировки</summary>

**Когда ORM выводит условие JOIN?**

Когда связь однозначна по внешнему ключу или передана через relationship. При неоднозначности задают нужный путь или ON.

**Чем JOIN отличается от загрузки отношения?**

JOIN задаёт строки результата и условия. Способ заполнения ORM-атрибута выбирается отдельно.

</details>

## Критерии хорошего ответа

Объясни, как выбирается условие ON и почему левая строка сохраняется. Отдельно скажи, загрузится ли при этом коллекция `cards` на объекте.

## Задача

В `main.py` реализуй `orders_for_email(User, Order, email)`. Верни выражение `select(Order)` с JOIN к User, фильтром по `User.email` и сортировкой по `Order.id`; выполнять запрос не нужно. Например, при заказах 7 и 2 выбранного пользователя и заказе 3 другого результат содержит заказы 2 и 7 в таком порядке.

## Шпаргалка

### Краткий конспект

- Сначала проследи пары строк и обязательность левой строки, затем тип выбранного результата.
- Порядок совпавших строк задавай явным ORDER BY.

## Источники

- [SQLAlchemy 2.0 — Joins](https://docs.sqlalchemy.org/en/20/orm/queryguide/select.html#joins)
