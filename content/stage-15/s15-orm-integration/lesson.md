# ORM integration

> [!IMPORTANT]
> **P0 · вероятность на интервью: high · 12 минут.** Pydantic v2 — validation boundary основной FastAPI trajectory.

API выдаёт участников вместе с командами. Измерь, сколько SQL-запросов вызывает чтение атрибутов при построении публичной модели.

API выдаёт участников вместе с командами. Измерь, сколько SQL-запросов вызывает чтение атрибутов при построении публичной модели.

## Учебные цели

- Разделять модели хранения и выходные схемы.
- Проверять число запросов при сериализации связанных объектов.

## Теория

### Что это

`from_attributes=True` разрешает Pydantic читать именованные атрибуты объекта ORM. Публичная схема объявляет только те поля и связи, которые нужны ответу.

### Как работает

При преобразовании связанного объекта Pydantic вызывает обычное чтение атрибута. SQLAlchemy может загрузить незагруженную связь в этот момент. `selectinload` заранее выбирает соответствующие связи дополнительным запросом по идентификаторам.

### Где используется в backend

Если маршрут выдаёт страницу пользователей со связанными данными, запрашивай нужные отношения явно, затем строй публичную схему внутри известного срока жизни сессии.

### Важный нюанс / ограничение

Одна схема сериализации не устраняет N+1. В AsyncSession неявный I/O при чтении lazy-атрибута может завершиться ошибкой `MissingGreenlet`. При закрытой сессии незагруженному атрибуту тоже может не хватить источника данных.

## Модель понимания

В первом проходе есть запрос участников и по одному запросу команды для каждого участника. Во втором — запрос участников и пакетная загрузка команд. Пример считает SELECT на SQLite в памяти.

## Что нужно знать на Junior

### Обязательно

- атрибуты ORM
- отдельная публичная модель
- незагруженное отношение может обратиться к базе

## Примеры кода

Сохрани пример в отдельном файле, например `demo.py`, и запусти `python demo.py` в окружении проекта с Python 3.12 и Pydantic 2.11.7. Для примера с ORM дополнительно нужен SQLAlchemy 2.0.43.

```python
from pydantic import BaseModel, ConfigDict
from sqlalchemy import ForeignKey, create_engine, event, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, selectinload

class Base(DeclarativeBase):
    pass

class Team(Base):
    __tablename__ = "team"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]

class Member(Base):
    __tablename__ = "member"
    id: Mapped[int] = mapped_column(primary_key=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("team.id"))
    team: Mapped[Team] = relationship()

class TeamView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    name: str

class MemberView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    team: TeamView

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)
with Session(engine) as session:
    session.add_all([Member(team=Team(name="alpha")), Member(team=Team(name="beta"))])
    session.commit()

selects = []
@event.listens_for(engine, "before_cursor_execute")
def count_select(connection, cursor, statement, params, context, many):
    if statement.lstrip().upper().startswith("SELECT"):
        selects.append(statement)

def measure(query):
    selects.clear()
    with Session(engine) as session:
        records = session.scalars(query.order_by(Member.id)).all()
        result = [MemberView.model_validate(row).model_dump() for row in records]
    return result, len(selects)

lazy, lazy_count = measure(select(Member))
loaded, loaded_count = measure(select(Member).options(selectinload(Member.team)))
print(lazy == loaded, lazy_count, loaded_count)
print(loaded)
```

Ожидаемый вывод:

```text
True 3 2
[{'id': 1, 'team': {'name': 'alpha'}}, {'id': 2, 'team': {'name': 'beta'}}]
```

## Типичные ошибки

Начать преобразование ORM-объектов после закрытия сессии и рассчитывать, что незагруженные связи появятся сами.

## Практика

**A · Предсказание.** Почему при командах `"alpha"` и `"beta"` первый проход делает три SELECT?

**B · Найди ошибку.** Изменится ли JSON после пакетной загрузки?

**D · Самостоятельная проверка.** Сделай третьего участника разной команды и сравни число запросов для обоих подходов.

## Вопросы с собеседований

### Основной вопрос

Что делает from_attributes при построении ответа из ORM?

### Дополнительный вопрос

Как обнаружить и уменьшить N+1 при вложенной схеме?

Сначала ответь вслух или запиши ответ, затем сравни с примером.

## Хорошие ответы

### Короткий ответ

Pydantic читает ORM-атрибуты, объявленные в выходной модели.

### Нормальный ответ уровня Junior

> Я заранее определяю нужные поля ответа и загружаю связи в запросе. Иначе чтение свойств при построении схемы способно вызвать отдельный SQL для каждой записи.

### Углубление / дополнительный вопрос

Измеряю запросы в новой сессии. Для подходящих отношений использую `selectinload` и проверяю число запросов и сам JSON.

## Критерии хорошего ответа

### Что обязательно упомянуть

- атрибуты ORM
- отдельная публичная модель
- незагруженное отношение может обратиться к базе

### Частые неправильные ответы

- «model_dump автоматически оптимизирует обращения к БД».
- «Загрузка ORM-связи никогда не зависит от срока жизни сессии».

## Задача

Добавь третьего участника команды `"gamma"` и повтори сравнение. Для отдельной команды на каждого участника ожидаются четыре SELECT при ленивом обходе и два при `selectinload`. Проверь, что оба способа по-прежнему дают равный выходной список.

<details><summary>Первая подсказка</summary>

Считай запрос участников отдельно от запросов к командам.

</details>

<details><summary>Сверить ход рассуждения</summary>

Измеряй оба подхода в новых сессиях, чтобы уже загруженные атрибуты не исказили измерение.

</details>

## Шпаргалка

- ORM описывает хранение, публичная схема описывает ответ.
- `from_attributes` читает атрибуты.
- Стратегия загрузки связей задаётся до преобразования.
- Самопроверка. Почему сериализация вложенной связи может вызвать SQL даже без явного запроса в схеме Pydantic?

## Источники

- [Concepts · models](https://docs.pydantic.dev/2.11/concepts/models/)
- [SQLAlchemy · Relationship Loading Techniques](https://docs.sqlalchemy.org/en/20/orm/queryguide/relationships.html)
- [SQLAlchemy · Preventing Implicit IO with AsyncSession](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html#preventing-implicit-io-when-using-asyncsession)

Документация сверена с поведением Pydantic 2.11.7 в окружении проекта. Дата проверки: **2026-12-09**.
