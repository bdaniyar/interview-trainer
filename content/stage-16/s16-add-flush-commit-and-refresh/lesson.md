# Add, flush, commit and refresh

Гость выбрал номер 207. Сервису уже нужен номер брони для расчёта стоимости, но расчёт ещё может сорваться. В какой момент у брони появится `id` и когда её можно показать гостю как подтверждённую?

## Учебные цели

- Проследи путь от объекта Python до строки, которую найдёт следующая сессия.
- Получи ключ внутри транзакции и проверь, кто может отменить вставку.

## Теория

### Что это

`add` передаёт новый объект под управление сессии. `flush` отправляет ожидающие SQL-изменения внутри текущей транзакции. `commit` завершает этот набор изменений, а `refresh` перечитывает атрибуты объекта из базы.

### Как работает

После flush у вставленной строки часто уже есть сгенерированный id. Сессия может автоматически сделать flush перед некоторыми запросами. Commit тоже выполняет flush оставшихся изменений. По умолчанию после commit ORM помечает атрибуты истёкшими, поэтому их чтение в открытой сессии может загрузить новый снимок.

### Важный нюанс / ограничение

Значение id после flush не означает подтверждённую запись. Rollback может отменить вставку. Метод репозитория, которому нужен id, может выполнить flush, а решение о commit оставить владельцу сценария.

## Модель понимания

| Шаг в пустой SQLite | Что видит обработчик | Если сейчас сделать `rollback()` |
| --- | --- | --- |
| `add(booking)` | Объект ждёт вставки, `id` ещё `None` | Вставки не будет |
| `flush()` | Выполнен `INSERT`, у объекта есть ключ | Строка исчезнет |
| `refresh(booking)` | Вызван `SELECT` в той же транзакции | Строка всё ещё может исчезнуть |
| Успешный `commit()` | Транзакция завершена | Предыдущая запись останется |

## Что нужно знать на Junior

### Обязательно

Владелец всей операции решает, когда делать `commit()`. Если вложенная функция подтверждает вставку ради ключа, поздняя ошибка оставит неполную бронь.

### Полезно

У `refresh()` есть цена — дополнительное чтение. Оно полезно, если значение в БД уже поменялось, а объект об этом ещё не знает. Несохранённые правки перечитываемых полей могут потеряться.

## Примеры кода

Разберём откат. Проверь в отдельном файле на Python 3.12 с SQLAlchemy 2.0.43 и SQLite в памяти. В редакторе ниже у задания свой пример Run.

```python
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

class Base(DeclarativeBase):
    pass

class Booking(Base):
    __tablename__ = "bookings"
    id: Mapped[int] = mapped_column(primary_key=True)
    room: Mapped[int]

engine = create_engine("sqlite://")
Base.metadata.create_all(engine)
with Session(engine) as session:
    booking = Booking(room=207)
    session.add(booking)
    print(booking.id)
    session.flush()
    print(booking.id)
    session.execute(text("UPDATE bookings SET room = 208 WHERE id = :id"),
                    {"id": booking.id})
    print(booking.room)
    session.refresh(booking)
    print(booking.room)
    session.rollback()

with Session(engine) as reader:
    print(reader.scalars(select(Booking.room)).all())
```

Вывод по строкам — `None`, `1`, `207`, `208`, `[]`. SQLite назначила ключ во время `INSERT`. Текстовый `UPDATE` поменял номер комнаты только в таблице. После `refresh` тот же объект видит 208. Откат отменил обе записи, поэтому новый читатель получил пустой список.

## Типичные ошибки

`print(booking.id)` после отката может по-прежнему показать число. Для проверки сохранения прочитай строку из новой сессии. В PostgreSQL последовательность ключей тоже может оставить пропуск после отката.

## Практика

### Когда бронь увидит другой запрос?

В сессии A меняем комнату с 301 на 302 и на этот раз фиксируем изменения. `rooms()` каждый раз открывает новую сессию B. Пока A занята записью, B читает через другое соединение. Чтобы обе сессии работали с одной базой, возьмём временный файл SQLite.

Для каждой строки `print` запиши значения объекта и результат чтения, где оно есть. В какой момент они расходятся?

```python
from tempfile import TemporaryDirectory
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

class Base(DeclarativeBase):
    pass

class Booking(Base):
    __tablename__ = "bookings"
    id: Mapped[int] = mapped_column(primary_key=True)
    room: Mapped[int]

def rooms():
    with Session(engine) as reader:
        return reader.scalars(select(Booking.room)).all()

with TemporaryDirectory() as folder:
    engine = create_engine(f"sqlite:///{folder}/rooms.db")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        booking = Booking(room=301)
        session.add(booking)
        print(booking.id)
        session.flush()
        print(booking.id, rooms())
        session.execute(text("UPDATE bookings SET room = 302 WHERE id = :id"),
                        {"id": booking.id})
        print(booking.room, rooms())
        session.refresh(booking)
        print(booking.room, rooms())
        session.commit()
        print(rooms())
    engine.dispose()
```

Запусти в новом `demo.py` через **Run** или локально командой `python demo.py` с SQLAlchemy 2.0.43. Если панель файлов скрыта, временно добавь пример в конец стартового `main.py` и сверь последние пять строк. Затем убери пример. Замени только `commit()` на `rollback()` и предскажи, какие строки вывода изменятся.

<details><summary>Подсказка</summary>

Отметь отдельно, кому принадлежит каждый запрос. Где в программе появляется новое соединение, пока первое ещё занято?

</details>

<details><summary>Сверить объект, транзакцию и чтение</summary>

![Состояние одной брони на разных этапах записи](/lessons/flush-visibility.svg)

```text
None
1 []
301 []
302 []
[302]
```

После `flush` у объекта уже есть ключ 1. Текстовый `UPDATE` меняет строку в транзакции, но поле объекта хранит 301. `refresh` читает эту же строку через сессию автора и переносит 302 в объект. Для другого соединения вставка пока не зафиксирована.

Новый запрос после `commit` видит 302. При откате изменится только последняя строка вывода — `[]`. Если зафиксировать 301 сразу после `flush` и откатить только замену, останется `[301]`.

</details>

## Вопросы с собеседований

1. Зачем flush без commit?
2. Когда нужен refresh?

## Хорошие ответы

<details>
<summary>Сверить формулировки</summary>

**Зачем flush без commit?**

Я делаю flush, когда нужен ключ новой брони для следующего шага. Если шаг сорвётся, всё ещё можно откатить обе записи.

**Когда нужен refresh?**

Когда мне нужны значения, которые сейчас видны в БД. Например, после текстового UPDATE поле Python само не обновилось.

</details>

## Критерии хорошего ответа

Раздели получение ключа, повторное чтение и фиксацию. Объясни, почему `SELECT` внутри текущей транзакции ещё ничего не говорит об успехе будущего commit.

## Задача

В `main.py` реализуй `add_and_flush(session, entity)`. Вызови `add(entity)`, затем `flush()`, верни тот же объект. Commit не вызывай. Например, если подставная сессия присвоит `entity.id=8` внутри flush, возвращённый объект имеет id 8 и сохраняет исходную идентичность.

## Шпаргалка

### Проверка в редакторе

Оставь пример под `if __name__ == "__main__"`. Нажми **Run** или выполни `python main.py` в терминале. На пустой базе для комнаты 207 проверь смену `None` на `1`, тождество объекта и результат `[]` после отмены. **Check** отдельно проверит поведение функции при откате и фиксации нескольких записей. В старом черновике без демонстрации Run может ничего не вывести, Check по-прежнему вызывает функцию.


### Краткий конспект

- `add` ставит объект в очередь, `flush` отправляет SQL, `refresh` перечитывает поля. `commit` фиксирует транзакцию, `rollback` отменяет её.
- Как объяснишь коллеге, почему бронь с известным ключом пропала? В 16.9 разберём, как продолжить работу после ошибки вставки.

## Источники

- [SQLAlchemy 2.0 — Flushing and Committing](https://docs.sqlalchemy.org/en/20/orm/session_basics.html#flushing)
- [SQLAlchemy 2.0 — Refreshing / Expiring](https://docs.sqlalchemy.org/en/20/orm/session_state_management.html#refreshing-expiring)
