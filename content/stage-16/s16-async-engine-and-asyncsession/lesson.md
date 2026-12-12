# Async engine and AsyncSession

Администратор одновременно запрашивает брони комнат 207 и 308. Если обработчик одной комнаты отменит свою транзакцию, второй должен спокойно закончить чтение. Что можно разделить между этими задачами?

## Учебные цели

- Найди границы двух задач `asyncio.gather` и двух сессий.
- Сравни их с общей транзакцией из 16.10 и объясни, когда разделять работу опасно.

## Теория

### Что это

`AsyncEngine` управляет подключениями. Драйвер — библиотека, которая общается с базой данных. `async_sessionmaker(engine)` возвращает фабрику, то есть функцию-конструктор с настройками. Каждый вызов фабрики создаёт отдельную `AsyncSession` с её объектами и транзакцией.

### Как работает

Создай движок на срок жизни приложения. В каждом обработчике используй `async with maker() as session`. Методы с SQL I/O, например `execute`, `flush` и `commit`, требуют await. Для одной явной транзакции используй `async with session.begin()`. На остановке приложения освободи ресурсы через `await engine.dispose()`.

### Важный нюанс / ограничение

`AsyncSession` хранит изменяемое состояние одной операции. Если запускаешь независимые задачи через `gather`, дай каждой свою сессию. Async освобождает event loop на ожидании подходящего драйвера; CPU-обработка и синхронный код сами по себе асинхронными не становятся.

## Модель понимания

1. Приложение создаёт один движок и фабрику.
2. Задача A открывает сессию A и ожидает `SELECT` для комнаты 207. Пока драйвер занят, цикл событий может дать ход задаче B.
3. Задача B открывает сессию B и читает комнату 308. Закрытие A не завершает транзакцию B.
4. `gather` собирает значения в порядке аргументов, даже если B вернётся раньше A.

## Что нужно знать на Junior

### Обязательно

Движок управляет асинхронным драйвером, а отдельная сессия хранит состояние одной операции.

### Полезно

Каждой параллельной задаче нужна своя сессия. Движок и фабрика могут быть общими.

## Примеры кода

Локально в отдельном окружении Python 3.12 выполни `python -m pip install SQLAlchemy==2.0.43 aiosqlite==0.21.0`. Сохрани пример в `rooms.py` и запусти `python rooms.py`. В стандартном Python Runner этого драйвера нет. SQLite здесь использует временный файл, доступный разным подключениям.

```python
import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory
from sqlalchemy import URL, text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

async def main(path):
    engine = create_async_engine(URL.create("sqlite+aiosqlite", database=str(path)))
    make_session = async_sessionmaker(engine)

    async def count(room):
        async with make_session() as session:
            query = text("SELECT count(*) FROM bookings WHERE room = :room")
            return await session.scalar(query, {"room": room})

    try:
        async with engine.begin() as connection:
            await connection.execute(text("CREATE TABLE bookings (room INTEGER UNIQUE)"))
        async with make_session.begin() as writer:
            await writer.execute(text("INSERT INTO bookings VALUES (207)"))
        print(await asyncio.gather(count(207), count(308)))
    finally:
        await engine.dispose()

with TemporaryDirectory() as directory:
    asyncio.run(main(Path(directory) / "rooms.db"))
```

Вывод `[1, 0]`. `make_session.begin()` создала сессию записи и зафиксировала бронь при выходе без ошибки. Каждая из двух новых сессий получает одно число из `count(*)`. Для комнаты без записей SQL возвращает ноль. Этот результат ничего не говорит о выигрыше в скорости или параллельном исполнении SQL.

## Типичные ошибки

Если открыть одну сессию перед `gather` и передать её обеим задачам, они смогут менять состояние одной транзакции. В зависимости от момента вызова SQLAlchemy может отклонить пересекающиеся операции. Передавай фабрику. Если обе записи обязаны сохраниться вместе, выполни их последовательно в общей транзакции.

## Практика

Добавь запись 308 в тот же блок `writer`. Запроси через `gather` комнаты 409, 308 и 207. Сколько будет сессий чтения? Как изменится результат, если внутри блока сразу после второй вставки вызвать `await writer.rollback()` и выйти?

<details>
<summary>Подсказка</summary>

Посчитай вызовы `count` и сопоставь каждый со входом в `async with`.

</details>

<details>
<summary>Вторая подсказка</summary>

Обрати внимание на общую границу обеих вставок. Создание таблицы завершилось в отдельном блоке.

</details>

<details>
<summary>Сверить результат</summary>

Три сессии чтения. При фиксации обеих строк получишь `[0, 1, 1]`. В варианте с rollback обе вставки отменены, поэтому `[0, 0, 0]`.

</details>

## Вопросы с собеседований

1. Как связаны AsyncEngine и AsyncSession?
2. Можно ли передать одну AsyncSession нескольким задачам?

## Хорошие ответы

<details>
<summary>Сверить формулировки</summary>

**Как связаны AsyncEngine и AsyncSession?**

Движок управляет асинхронным драйвером, а отдельная сессия хранит состояние одной операции.

**Можно ли передать одну AsyncSession нескольким задачам?**

Каждой параллельной задаче нужна своя сессия. Движок и фабрика могут быть общими.

</details>

## Критерии хорошего ответа

Различи общие настройки и данные конкретной транзакции. Покажи, где драйвер может уступить управление.

## Задача

Самопроверка без Check. Сопоставь результаты двух запусков и своими словами объясни, почему две записи о брони и оплате в одной БД опасно разносить по независимым сессиям с собственными commit.

## Шпаргалка

### Краткий конспект

- Выдели общие ресурсы приложения и отдельное транзакционное состояние запроса.
- Перечисли точки, где действительно выполняется await.

## Источники

- [SQLAlchemy 2.0 — Asynchronous I/O](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [SQLAlchemy 2.0 — Using AsyncSession with Concurrent Tasks](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html#using-asyncsession-with-concurrent-tasks)
