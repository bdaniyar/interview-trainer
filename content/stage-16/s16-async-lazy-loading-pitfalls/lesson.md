# Async lazy-loading pitfalls

Асинхронный обработчик получил альбом, а сборщик JSON читает `album.tracks`. Незагруженный атрибут пытается отправить SQL там, где в коде нет await.

## Учебные цели

- Укажи строку, где чтение поля пытается выполнить второй запрос.
- Загрузи коллекцию до сборки ответа и проверь результат при пустом списке.

## Теория

### Что это

Ленивая загрузка отношений или обновление истёкших атрибутов способны вызвать ввод-вывод при обычном обращении к атрибуту. Для AsyncSession безопаснее заранее выбрать точки, где данные ожидаются явно.

### Как работает

`selectinload` получает нужные отношения внутри ожидаемого запроса. Альтернативы — явный `await session.refresh(album, ["tracks"])` или `AsyncAttrs.awaitable_attrs`, если модель использует AsyncAttrs. `lazy="raise"` помогает показать незапланированное чтение на тестовом пути.

### Важный нюанс / ограничение

`MissingGreenlet` может означать, что драйвер пытается выполнить асинхронный ввод-вывод вне ожидаемого контекста SQLAlchemy. Настройка `expire_on_commit=False` сохраняет уже загруженные значения после commit. Она не подгружает неизвестные отношения и не делает данные автоматически свежими.

## Модель понимания

`await session.get` загрузил альбом → список треков ещё неизвестен → `len(album.tracks)` сначала пытается получить список через SQL → в этой строке некуда поставить ожидание драйвера. При загрузке через `selectinload` оба запроса укладываются в один явный `await`.

## Что нужно знать на Junior

### Обязательно

Собери DTO — простой объект с полями ответа — после загрузки всех нужных связей. Если список треков не нужен, чтение связи можно исключить совсем.

### Полезно

Сохраняет уже загруженные значения после commit. Незагруженные связи сами не появятся.

## Примеры кода

Сохрани как `album.py` и выполни `python album.py` локально в окружении 16.17 (Python 3.12, `python -m pip install SQLAlchemy==2.0.43 aiosqlite==0.21.0`). В стандартном Python Runner этого драйвера нет. Пример использует временную БД в памяти.

```python
import asyncio
from sqlalchemy import ForeignKey, select
from sqlalchemy.exc import MissingGreenlet
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, selectinload

class Base(DeclarativeBase):
    pass

class Album(Base):
    __tablename__ = "albums"
    id: Mapped[int] = mapped_column(primary_key=True)
    tracks: Mapped[list["Track"]] = relationship()

class Track(Base):
    __tablename__ = "tracks"
    id: Mapped[int] = mapped_column(primary_key=True)
    album_id: Mapped[int] = mapped_column(ForeignKey("albums.id"))

async def main():
    engine = create_async_engine("sqlite+aiosqlite://")
    make_session = async_sessionmaker(engine)
    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        async with make_session() as session, session.begin():
            session.add(Album(tracks=[Track()]))
        async with make_session() as session:
            album = await session.get(Album, 1)
            try:
                print(len(album.tracks))
            except MissingGreenlet:
                print("неявное чтение")
        async with make_session() as session:
            result = await session.scalars(select(Album).options(selectinload(Album.tracks)))
            print(len(result.one().tracks))
    finally:
        await engine.dispose()

asyncio.run(main())
```

Сначала выводится `неявное чтение`, затем `1`. В первой сессии чтения поймали `MissingGreenlet`, чтобы продолжить демонстрацию. Во второй сессии чтения коллекция уже загружена внутри `await`. Обеим версиям нужна одна и та же строка `tracks`.

## Типичные ошибки

Лечить MissingGreenlet включением повторов или оборачиванием сериализации в общий try/except.

## Практика

Замени `[Track()]` на `[]`. Предскажи оба сообщения. Затем поставь перед первым `try`, который окружает чтение коллекции, строку `await session.refresh(album, ["tracks"])`. Как изменится вывод?

<details>
<summary>Подсказка</summary>

Отсутствие строк в базе и знание об этом в объекте — два разных состояния.

</details>

<details>
<summary>Вторая подсказка</summary>

Выясни, на какой строке ORM узнает, что коллекция пуста, в каждом варианте.

</details>

<details>
<summary>Сверить результат</summary>

Сначала увидишь `неявное чтение` и `0`. Даже для пустой коллекции требуется запрос. Явный `refresh` загрузит пустую коллекцию заранее, и обе строки станут `0`.

</details>

## Вопросы с собеседований

1. Как избежать неявного SQL при async-сериализации?
2. Что меняет expire_on_commit=False?

## Хорошие ответы

<details>
<summary>Сверить формулировки</summary>

**Как избежать неявного SQL при async-сериализации?**

Явно загрузить нужные отношения в ожидаемом запросе либо явно await нужный атрибут, затем подготовить DTO.

**Что меняет expire_on_commit=False?**

Сохраняет уже загруженные значения после commit. Незагруженные связи сами не появятся.

</details>

## Критерии хорошего ответа

Укажи потенциальный SQL при доступе к полю и место, где его можно явно дождаться. Объясни, зачем проверять сериализацию и с пустой коллекцией.

## Задача

Самопроверка без Check. Для двух вариантов выведи длину коллекции после её явной загрузки. Объясни своими словами, почему одно лишь `expire_on_commit=False` не исправило бы исходный пример.

## Шпаргалка

### Краткий конспект

- Для каждого поля ответа отследи состояние загрузки и явное место await.
- Отдельный тест должен читать ответ после той же последовательности запросов и commit.

## Источники

- [SQLAlchemy 2.0 — Preventing Implicit IO when Using AsyncSession](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html#preventing-implicit-io-when-using-asyncsession)
