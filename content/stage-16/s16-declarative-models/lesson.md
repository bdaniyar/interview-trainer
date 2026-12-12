# Declarative models

В сервисе заявки хранятся в таблице. Нужно читать id и тему как поля Python-объекта, сохранив первичный ключ и ограничения в схеме базы.

## Учебные цели

- Проследи, как `Ticket.subject` превращается в обязательный столбец.
- Проверь значение по умолчанию и случай, когда пользователь явно передал `False`.

## Теория

### Что это

Декларативное сопоставление связывает класс с таблицей, а атрибуты экземпляра — со значениями конкретной строки. Общий класс на основе `DeclarativeBase` собирает описания таблиц в `Base.metadata`.

### Как работает

`Mapped[T]` сообщает тип атрибута ORM. `mapped_column(...)` задаёт параметры SQL-столбца: длину, первичный ключ, уникальность и другие свойства. `__tablename__` задаёт имя таблицы. При `unique=True, index=True` SQLAlchemy объявляет уникальный индекс.

### Важный нюанс / ограничение

`default=True` применяется SQLAlchemy при INSERT без значения. Он отличается от `server_default`, который действует в самой БД, и не обязательно виден у нового объекта до отправки INSERT. Изменение класса само не обновляет существующую рабочую схему. Для этого применяют проверенную миграцию.

## Модель понимания

`class Ticket` описывает таблицу, `Ticket(subject=...)` создаёт объект в памяти. Сначала `create_all` создаст таблицу в пустой БД, затем `flush` отправит ожидающие вставки. Только после вставки SQLite присвоит новой заявке номер.

## Что нужно знать на Junior

### Обязательно

DeclarativeBase собирает metadata, а Mapped и mapped_column описывают типы и свойства столбцов.

### Полезно

Версионируемая миграция. Объявление модели задаёт нужное состояние для новой версии кода.

## Примеры кода

Выполни отдельным файлом в Python 3.12 с SQLAlchemy 2.0.43 и SQLite в памяти. Задаче ниже нужен другой класс, `User`.

```python
from sqlalchemy import String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

class Base(DeclarativeBase):
    pass

class Ticket(Base):
    __tablename__ = "tickets"
    id: Mapped[int] = mapped_column(primary_key=True)
    subject: Mapped[str] = mapped_column(String(80))

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)
with Session(engine) as session:
    ticket = Ticket(subject="Сброс пароля")
    session.add(ticket)
    session.flush()
    print(ticket.id, ticket.subject)
```

Получаем `1 Сброс пароля`. `add` передаёт объект сессии для вставки. Вызов `flush` выполняет INSERT и заполняет `id`. Если переставить `print` выше `flush`, увидишь `None Сброс пароля`. Закрытие сессии без commit отменит вставку.

## Типичные ошибки

Считать, что SQLite отвергнет слишком длинную строку только из-за `String(80)`. Это объявление длины в схеме. Для такой проверки на SQLite нужно отдельное ограничение или валидация ввода.

## Практика

Для `Ticket.subject` приложение должно хранить обязательную строку, а для `closed_at` — дату или неизвестность. Какие типы и ограничения ожидаешь увидеть у каждого атрибута?

<details>
<summary>Подсказка</summary>

Укажи тип поля в Python и сопоставь допустимый `None` со свойством `nullable` в таблице.

</details>

<details>
<summary>Вторая подсказка</summary>

Поля с `Mapped[str]` и `Mapped[datetime | None]` дают разные правила, если не задать `nullable` вручную. Проверь `Ticket.__table__.c.subject.nullable`.

</details>

<details>
<summary>Сверить результат</summary>

Тема остаётся `Mapped[str]` с обязательным значением. Для допускающего отсутствие даты поля подойдёт `Mapped[datetime | None]`. Явное ограничение БД можно прописать в `mapped_column`; действующую таблицу меняют миграцией.

</details>

## Вопросы с собеседований

1. Как класс SQLAlchemy сопоставляется с таблицей?
2. Что обновляет существующую схему БД?

## Хорошие ответы

<details>
<summary>Сверить формулировки</summary>

**Как класс SQLAlchemy сопоставляется с таблицей?**

DeclarativeBase собирает metadata, а Mapped и mapped_column описывают типы и свойства столбцов.

**Что обновляет существующую схему БД?**

Версионируемая миграция. Объявление модели задаёт нужное состояние для новой версии кода.

</details>

## Критерии хорошего ответа

Назови отличие описания таблицы от экземпляра и укажи момент, когда БД присваивает ключ. Объясни своими словами, почему одного изменения класса для старой базы мало.

## Задача

В `main.py` определи `User` через существующие `DeclarativeBase`, `Mapped` и `mapped_column`. Имя таблицы `users`, поля `id` — целый первичный ключ, `email` — строка длиной до 320 с `unique=True` и `index=True`, `active` — булево поле с Python-default `True`. Например, добавь `User(email="a@example.com")` в пустую SQLite и выполни flush. После INSERT объект имеет id и `active=True`.

## Шпаргалка

### Краткий конспект

- Класс описывает таблицу, экземпляр представляет одну строку, metadata описывает всю схему моделей.
- Сравни `default` приложения и `server_default` БД.

## Источники

- [SQLAlchemy 2.0 — Declarative Table Configuration](https://docs.sqlalchemy.org/en/20/orm/declarative_tables.html)
