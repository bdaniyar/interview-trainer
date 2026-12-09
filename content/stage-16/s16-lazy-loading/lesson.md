# Lazy loading

Доска уже прочитана, но карточки нужны только на части экранов. Узнаем, когда ORM загрузит коллекцию и почему важно понимать срок жизни сессии.

## Учебные цели

- Проверь на примере свой ответ на вопрос «Когда ленивая коллекция вызывает SQL?».
- Примени механизм к задаче из практики и объясни ограничение.

## Теория

### Что это

Ленивая загрузка переносит чтение связи до первого обращения к незагруженному атрибуту. В синхронной Session обращение к `board.cards` может сразу отправить SQL.

### Как работает

После SELECT родителя карта состояния ORM знает, какие поля ещё не загружены. При первом обращении оно читает коллекцию по внешнему ключу и сохраняет значения на объекте. При повторном чтении загруженного атрибута новый SQL обычно не нужен, пока состояние не истекло.

### Важный нюанс / ограничение

После отделения объекта от сессии незагруженной связи неоткуда получить данные, возможен `DetachedInstanceError`. Чтобы этот эффект был виден до выдачи ответа, используй явную загрузку или `raiseload` и проверяй запросы в тесте.

## Модель понимания

Поле объекта может быть либо данными, либо точкой отложенного чтения.

## Что нужно знать на Junior

### Обязательно

При обращении к незагруженному отношению связанного с сессией объекта.

### Полезно

Были ли прочитаны все нужные атрибуты или заранее сформирован DTO.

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
    board = session.scalars(select(Board).where(Board.name == "ready")).one()
    print("cards" in inspect(board).unloaded, len(statements))
    assert len(board.cards) == 2
    print("cards" in inspect(board).unloaded, len(statements))
    assert len(board.cards) == 2
    print(len(statements))
```

Получаем `True 1`, `False 2`, затем `2`. Коллекция прочитана при первом доступе, отделяя его от повторного доступа к загруженным данным.

## Типичные ошибки

Измерять запросы только до сериализации ответа и упустить SQL атрибутов.

## Практика

Обработчик загрузил только доску и закрыл Session. Сериализатор впервые читает `board.cards`. Что произойдёт? Как подготовить нужное поле раньше?

<details>
<summary>Подсказка</summary>

Проверь, были ли карточки загружены до закрытия сессии.

</details>

<details>
<summary>Сверить результат</summary>

Незагруженная коллекция может вызвать DetachedInstanceError. Явно загрузи её до закрытия и собери DTO из известных значений.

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

Назови исходное состояние, объясни следующий шаг и опиши наблюдаемый результат для примера этого урока. Укажи, при каком изменении входа или контекста результат будет другим.

## Задача

Реши сценарий из раздела «Практика» и объясни ожидаемое наблюдение своими словами. Затем измени ровно одно условие и проверь свой прогноз.

## Шпаргалка

### Краткий конспект

- Поле объекта может быть либо данными, либо точкой отложенного чтения.
- Проверь ненагруженный путь и повторный доступ по отдельности.

## Источники

- [SQLAlchemy 2.0 — Lazy Loading](https://docs.sqlalchemy.org/en/20/orm/queryguide/relationships.html#lazy-loading)
