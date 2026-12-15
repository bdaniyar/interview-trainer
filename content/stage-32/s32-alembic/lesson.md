# Alembic

## Учебные цели

- Объяснить, зачем хранить последовательность миграций и проверять autogenerate.
- Разработать совместимое изменение схемы с проверкой старых данных и плана отката.

## Теория

### Что это

Сервис заявок уже используется. Хотим переименовать колонку и сделать обязательной новую. Python-модель и существующая схема могут разойтись. Alembic управляет версиями схемы и последовательностью операций для перехода между ними.

### Как работает

1. `alembic revision --autogenerate -m "add priority"` сравнивает текущую схему с переданным `target_metadata` и предлагает файл upgrade/downgrade. Иногда изменение имени выглядит как добавление и удаление, а значение и ограничения требуют ручной проверки. Просмотри SQL, индексы, данные и обратимость.
2. `alembic upgrade head` выполняет нужные ревизии из графа. В тесте меняй одноразовую БД от старой версии с представительными строками, проверяй значения после перехода и только потом запускай на целевом окружении.
3. Expand/contract помогает нескольким версиям приложения. Сначала добавь совместимое поле, затем заполни подтверждённые значения и переключи чтение и запись. После проверки старого трафика и полного backfill добавь ограничения, а позже убери прежнее поле.
4. Порядок rollback зависит от миграции. Деструктивный downgrade может удалить данные и не восстановит записанные значения. Резервная копия и проверенное восстановление — отдельный план, когда откат схемы не возвращает нужные данные.

### Важный нюанс / ограничение

SQLite batch operations могут пересоздать таблицу; так можно проверить сохранность тестовых строк. В PostgreSQL отдельные операции имеют другие SQL, блокировки, возможности транзакций и стоимость. Не делай выводов о production по одному успешному запуску SQLite.

## Модель понимания

У приложения есть версия кода, у базы — версия схемы. На переходе некоторые версии живут одновременно. Каждому промежуточному шагу нужен допустимый контракт чтения и записи.

## Что нужно знать на Junior

- Autogenerate создаёт предложение, upgrade изменяет схему.
- Миграция на пустой базе и на реальных старых строках — разные проверки.
- Expand/contract и границы обратимости.

## Примеры кода

В старой таблице есть одна заявка. Если добавить колонку без значения по умолчанию, что увидит читатель? Этот короткий опыт запускается в Python 3.12 со встроенным SQLite командой `python demo.py`.

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE ticket (id INTEGER PRIMARY KEY)")
db.execute("INSERT INTO ticket VALUES (1)")
db.execute("ALTER TABLE ticket ADD COLUMN priority INTEGER")
print(db.execute("SELECT id, priority FROM ticket").fetchall())
db.close()
```

Получишь `[(1, None)]`. Старая строка сохранилась, а значению SQL `NULL` в Python соответствует `None`. Заполнив старую строку, мы пока не исключили появление новой пустой.

## Типичные ошибки

- Применить сгенерированный drop старой колонки вместо переименования без оценки потери данных.
- Добавить `NOT NULL` до заполнения и получить отказ на старых строках.
- Связать готовность миграции только с тестом на чистой базе.

## Практика

Заявка 1 создана до миграции. Мы заполняем её приоритет, но старый клиент успевает записать заявку 2 без этого поля. Перед запуском предскажи список ID перед последним заполнением и состояние таблицы после миграции.

Сохрани блок как `demo.py`. В локальном окружении Python 3.12 выполни `python -m pip install alembic==1.19.1 SQLAlchemy==2.0.43` и `python demo.py`. Для этого опыта нужен Alembic вне встроенного Runner. Каждый запуск создаёт новую SQLite в памяти. `Operations` выполняет операции напрямую, без журнала `alembic_version`.

Для второго запуска убери **только** команду `UPDATE ticket SET priority=2 WHERE priority IS NULL`. Чтение списка ID оставь. На каком этапе сломается переход? Почему важен момент остановки старых клиентов?

```python
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations

engine = sa.create_engine("sqlite://")
with engine.begin() as conn:
    conn.execute(sa.text("CREATE TABLE ticket (id INTEGER PRIMARY KEY, title TEXT NOT NULL)"))
    conn.execute(sa.text("INSERT INTO ticket VALUES (1, 'Старая заявка')"))
    op = Operations(MigrationContext.configure(conn))
    op.add_column("ticket", sa.Column("priority", sa.Integer(), nullable=True))
    assert conn.execute(sa.text("SELECT title, priority FROM ticket")).one() == ("Старая заявка", None)
    conn.execute(sa.text("UPDATE ticket SET priority=2 WHERE id=1"))
    # Старый клиент пропускает новое поле.
    conn.execute(sa.text("INSERT INTO ticket(id, title) VALUES (2, 'Новая заявка')"))
    print(conn.execute(sa.text("SELECT id FROM ticket WHERE priority IS NULL")).all())
    # В этом опыте старый клиент остановлен. Значение 2 согласовано с продуктом.
    conn.execute(sa.text("UPDATE ticket SET priority=2 WHERE priority IS NULL"))
    with op.batch_alter_table("ticket") as batch:
        batch.alter_column("priority", existing_type=sa.Integer(), nullable=False)
    result = conn.execute(sa.text("SELECT title, priority FROM ticket ORDER BY id")).all()
    assert result == [("Старая заявка", 2), ("Новая заявка", 2)]
    assert not next(col for col in sa.inspect(conn).get_columns("ticket") if col["name"] == "priority")["nullable"]
    print(result)
```

<details><summary>Подсказка</summary>

Проследи две вставки отдельно. Какое значение оказывается во второй строке и когда база впервые обязана проверить ограничение для неё?

</details>

<details><summary>Сверить результат</summary>

До последнего заполнения запрос вернёт `[(2,)]`. С заполнением приоритет обеих заявок равен 2. Без него при выходе из `batch_alter_table` Alembic копирует строки в новую таблицу SQLite с ограничением `NOT NULL`. Вторая строка приводит к `IntegrityError`. Если старый клиент продолжает запись, такая строка может появиться даже после заполнения. Сначала переведи всех писателей на новый контракт. Серверное значение по умолчанию помогает для пропущенного поля, но не исправляет явный `NULL`.

</details>

## Вопросы с собеседований

1. Что проверишь, прежде чем применить alembic revision --autogenerate?
2. Как поэтапно добавить обязательную колонку при активных клиентах старой версии?

## Хорошие ответы

Проверяю связи ревизий и реальные операции upgrade/downgrade. Переименование может выглядеть как drop/add. Тестирую на прежней схеме с данными и проверяю модель, ограничения и результат. Во время rolling upgrade оцениваю совместимость версий.

Начинаю с nullable поля или совместимого правила записи. Заполняю данные и проверяю, что они согласованы. Перевожу версии на новый контракт, накладываю NOT NULL и убираю прежнюю колонку лишь после подтверждения отсутствия старых зависимостей.

## Критерии хорошего ответа

- Autogenerate — черновик
- Проверка старых данных и downgrade
- Граница выбранной базы
- Совместимое расширение
- Проверенное заполнение
- Позднее ужесточение

## Задача

Модифицируй пример, добавив две старые строки и одну с неизвестным приоритетом. Сначала проверь, что ограничение ломается без backfill. Затем задай допустимую политику и повтори. Объясни, почему rollback после удаления колонки может требовать резервной копии.

## Шпаргалка

- Autogenerate предлагает, человек проверяет структуру и данные.
- Старый и новый код должны пережить промежуточную схему.
- Гарантии SQLite и production PostgreSQL проверяются отдельно.

## Источники

- [Alembic: Auto Generating Migrations](https://alembic.sqlalchemy.org/en/latest/autogenerate.html)
- [Alembic: Running Batch Migrations](https://alembic.sqlalchemy.org/en/latest/batch.html)
- [Alembic: Tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html)
