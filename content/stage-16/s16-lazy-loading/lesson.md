# Lazy loading

Доска уже прочитана, но карточки нужны только на части экранов. Узнаем, когда ORM загрузит коллекцию и почему важно понимать срок жизни сессии.

## Учебные цели

- Проверь состояние коллекции до первого чтения и после него.
- Выясни, почему одна и та же строка при закрытой сессии иногда работает, а иногда падает.

## Теория

### Что это

Ленивая загрузка переносит чтение связи до первого обращения к незагруженному атрибуту. В синхронной Session обращение к `board.cards` может сразу отправить SQL.

### Как работает

После SELECT родителя ORM помнит, какие поля ещё не загружены. При первом обращении она читает коллекцию по внешнему ключу и сохраняет значения на объекте. При повторном чтении загруженного атрибута новый SQL обычно не нужен, пока состояние не истекло.

### Важный нюанс / ограничение

После отделения объекта от сессии незагруженной связи неоткуда получить данные, возможен `DetachedInstanceError`. Чтобы этот эффект был виден до выдачи ответа, используй явную загрузку или `raiseload` и проверяй запросы в тесте.

## Модель понимания

`SELECT доски → cards в unloaded → len(board.cards) → SELECT карточек → cards загружено`. Множество `inspect(board).unloaded` перечисляет пока неизвестные поля. Сам просмотр этого множества не загружает карточки.

## Что нужно знать на Junior

### Обязательно

При обращении к незагруженному отношению связанного с сессией объекта.

### Полезно

Для ответа API собери DTO — набор готовых значений, например словарь с именем доски и числом карточек — пока сессия может загрузить отношения.

## Примеры кода

Запусти с Python 3.12, SQLAlchemy 2.0.43 и SQLite в памяти. Событие `before_cursor_execute` позволяет считать запросы перед отправкой.

```python
from sqlalchemy import ForeignKey, String, create_engine, event, inspect, select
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

statements = []
@event.listens_for(engine, "before_cursor_execute")
def count_selects(conn, cursor, statement, parameters, context, executemany):
    if statement.startswith("SELECT"):
        statements.append(statement)
with Session(engine) as session:
    board = session.scalars(select(Board).where(Board.name == "ready")).one()
    print("cards" in inspect(board).unloaded, len(statements))
    print(len(board.cards))
    print("cards" in inspect(board).unloaded, len(statements))
    print(len(board.cards), len(statements))
```

Получаем `True 1`, затем `2` карточки, `False 2` и `2 2`. За первым чтением коллекции стоит новый запрос, а при повторном число SELECT остаётся равным двум.

## Типичные ошибки

Измерять запросы только до сериализации ответа и упустить SQL атрибутов.

## Практика

Выбери доску `"empty"`. Перенеси только последний `print` за пределы `with`. Затем перенеси за пределы `with` и два предыдущих `print`. В каком случае получишь ошибку при попытке прочитать карточки?

<details>
<summary>Подсказка</summary>

Проверь, были ли карточки загружены до закрытия сессии.

</details>

<details>
<summary>Вторая подсказка</summary>

Даже если карточек нет, только запрос к БД позволит отличить пустой список от ещё не прочитанного.

</details>

<details>
<summary>Сверить результат</summary>

В первом варианте последняя строка `0 2`. Список уже прочитан и пуст. Во втором первое обращение к `board.cards` произойдёт после закрытия и вызовет `DetachedInstanceError`. Объект отделён от сессии, которая могла бы получить недостающие данные.

</details>

## Вопросы с собеседований

1. Когда ленивая коллекция вызывает SQL?
2. Что проверить при сериализации после закрытия Session?

## Хорошие ответы

<details>
<summary>Сверить формулировки</summary>

**Когда ленивая коллекция вызывает SQL?**

При обращении к незагруженному отношению связанного с сессией объекта.

**Что проверить при сериализации после закрытия Session?**

Были ли прочитаны все нужные атрибуты или заранее сформирован DTO.

</details>

## Критерии хорошего ответа

Покажи, где появилась вторая команда SQL и как перемещение одной строки меняет доступность поля после закрытия сессии.

## Задача

Самопроверка без Check. Для пустой доски подготовь `{"name": "empty", "count": 0}` внутри сессии и распечатай словарь после закрытия. Объясни, сколько запросов потребуется и на каких строках они выполнятся.

## Шпаргалка

### Краткий конспект

- Поле объекта может быть либо данными, либо точкой отложенного чтения.
- Проверь ненагруженный путь и повторный доступ по отдельности.

## Источники

- [SQLAlchemy 2.0 — Lazy Loading](https://docs.sqlalchemy.org/en/20/orm/queryguide/relationships.html#lazy-loading)
