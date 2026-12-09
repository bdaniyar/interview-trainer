# Async lazy-loading pitfalls

Асинхронный обработчик получил альбом, а сборщик JSON читает `album.tracks`. Незагруженный атрибут пытается отправить SQL там, где в коде нет await.

## Учебные цели

- Проверь на примере свой ответ на вопрос «Как избежать неявного SQL при async-сериализации?».
- Примени механизм к задаче из практики и объясни ограничение.

## Теория

### Что это

Ленивая загрузка отношений или обновление истёкших атрибутов способны вызвать ввод-вывод при обычном обращении к атрибуту. Для AsyncSession безопаснее заранее выбрать точки, где данные ожидаются явно.

### Как работает

`selectinload` получает нужные отношения внутри ожидаемого запроса. Альтернативы — явный `await session.refresh(album, ["tracks"])` или `AsyncAttrs.awaitable_attrs`, если модель использует AsyncAttrs. `lazy="raise"` помогает показать незапланированное чтение на тестовом пути.

### Важный нюанс / ограничение

`MissingGreenlet` может означать, что драйвер пытается выполнить асинхронный ввод-вывод вне ожидаемого контекста SQLAlchemy. Настройка `expire_on_commit=False` сохраняет уже загруженные значения после commit. Она не подгружает неизвестные отношения и не делает данные автоматически свежими.

## Модель понимания

Для каждого поля ответа отследи состояние загрузки и явное место await.

## Что нужно знать на Junior

### Обязательно

Явно загрузить нужные отношения в ожидаемом запросе либо явно await нужный атрибут, затем подготовить DTO.

### Полезно

Сохраняет уже загруженные значения после commit. Незагруженные связи сами не появятся.

## Примеры кода

Запусти пример локально с SQLAlchemy 2.0.43 и драйвером `aiosqlite==0.21.0`. В стандартном Python Runner SQLite-драйвер для asyncio не установлен. Пример использует временную БД в памяти.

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

Сначала выводится `неявное чтение`, затем `1`. Во второй сессии коллекция загружена внутри await и доступна сборщику ответа.

## Типичные ошибки

Лечить MissingGreenlet включением повторов или оборачиванием сериализации в общий try/except.

## Практика

Отношение заранее загрузилось, затем сервис сделал commit с настройками по умолчанию. Гарантирует ли исходная загрузка, что последующее чтение всех атрибутов не потребует SQL?

<details>
<summary>Подсказка</summary>

Отдельно проверь состояние атрибутов до и после commit.

</details>

<details>
<summary>Сверить результат</summary>

Commit может пометить атрибуты истёкшими. Для нужного ответа собери DTO до окончания известной границы или явно прочитай необходимые поля после. Сохранение уже загруженных данных через `expire_on_commit=False` нужно выбирать с учётом их свежести.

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

Назови исходное состояние, объясни следующий шаг и опиши наблюдаемый результат для примера этого урока. Укажи, при каком изменении входа или контекста результат будет другим.

## Задача

Реши сценарий из раздела «Практика» и объясни ожидаемое наблюдение своими словами. Затем измени ровно одно условие и проверь свой прогноз.

## Шпаргалка

### Краткий конспект

- Для каждого поля ответа отследи состояние загрузки и явное место await.
- Отдельный тест должен читать ответ после той же последовательности запросов и commit.

## Источники

- [SQLAlchemy 2.0 — Preventing Implicit IO when Using AsyncSession](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html#preventing-implicit-io-when-using-asyncsession)
