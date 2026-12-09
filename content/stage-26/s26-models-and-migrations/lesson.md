# Models and migrations

## Учебные цели

- Различать объявление модели, план миграции и схему в БД.
- Показать, как добавить колонку на базе с существующими строками.

## Теория

### Что это

Каталог уже хранит книги, и теперь редактору нужен год издания. Поле в `models.py` описывает целевое состояние Python-модели. Миграция хранит последовательность операций, которая приводит существующую БД к этой схеме.

### Как работает

1. Измени модель. `python manage.py makemigrations` сравнит описания моделей с состоянием из графа миграций и создаст файл операций.
2. Проверь зависимости и сгенерированные операции перед добавлением в Git. `showmigrations` показывает отметки применения, `sqlmigrate` помогает прочитать SQL для выбранного backend, а `migrate` выполняет доступные операции и записывает историю применения.
3. Для уже заполненной таблицы можно сначала добавить nullable-колонку, затем заполнить данные отдельной миграцией и только после проверки добавить `NOT NULL`. Если нужно сохранить совместимость при обновлении нескольких реплик, учитывай промежуточную схему и код, который в этот момент будет читать или писать таблицу.
4. В data migration через `RunPython` бери историческую модель из переданного `apps.get_model`, чтобы старый файл работал и после новых изменений `models.py`.

### Важный нюанс / ограничение

На большой таблице объём обновления и время блокировки важно оценить заранее на выбранном backend. Код ниже показывает сохранение строки на SQLite. Он не измеряет блокировки PostgreSQL и не заменяет тест миграции на тестовой базе проекта.

## Модель понимания

Миграция — версия процедуры преобразования. Результат должен быть корректным и на пустой базе, и на базе с данными предыдущей версии.

## Что нужно знать на Junior

- Что создаёт `makemigrations` и что изменяет `migrate`.
- Зачем проект хранит файлы миграций вместе с кодом.
- Почему функцию миграции данных привязывают к исторической модели.

## Примеры кода

Запусти файл локально в Python-окружении с Django 5.2 (`python -m pip install "Django~=5.2.0"`). Учебный Python Runner не включает Django. Пример напрямую применяет операции `Migration` к SQLite в памяти. Обычный `migrate` дополнительно строит граф и ведёт журнал применённых миграций.

```python
from django.conf import settings

settings.configure(DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}})
import django
django.setup()

from django.db import connection, migrations, models
from django.db.migrations.state import ProjectState

first = migrations.Migration("0001_initial", "catalog")
first.operations = [migrations.CreateModel(
    name="Book", fields=[("id", models.AutoField(primary_key=True)), ("title", models.CharField(max_length=100))],
)]
with connection.schema_editor() as editor:
    old_state = first.apply(ProjectState(), editor)
old_state.apps.get_model("catalog", "Book").objects.create(title="Django Patterns")

second = migrations.Migration("0002_year", "catalog")
second.operations = [migrations.AddField("book", "published_year", models.PositiveIntegerField(null=True))]
with connection.schema_editor() as editor:
    new_state = second.apply(old_state, editor)
book = new_state.apps.get_model("catalog", "Book").objects.get()
assert (book.title, book.published_year) == ("Django Patterns", None)
print(book.title, book.published_year)
```

## Типичные ошибки

- Сгенерировать файл и считать, что схема на сервере уже обновилась.
- Вызвать текущий класс модели из исторической миграции данных, которая будет выполняться позже.
- Объявить обязательную колонку для старых строк без правила заполнения.

## Практика

У `Book` уже есть 100 записей. Для нового `published_year` правильный год известен только для 80 книг. Можно ли проставить 2020 остальным ради `NOT NULL`? Какой порядок миграций сохранит факты и позволит продолжить работу приложения?

<details>
<summary>Сверка рассуждения</summary>

Сначала добавь nullable-поле и заполни 80 подтверждённых значений. Для остальных сохрани NULL, пока бизнес-правило допускает неизвестный год. `NOT NULL` имеет смысл после определения и завершения валидного backfill.

</details>

## Вопросы с собеседований

1. Чем makemigrations отличается от migrate?
2. Как добавить обязательное поле в уже заполненную таблицу?

## Хорошие ответы

makemigrations сравнивает состояние моделей с графом миграций. Файл операций можно проверить и сохранить в Git. migrate выбирает неприменённые операции с учётом зависимостей и записывает применение.

Выбираю правило для существующих строк и безопасный rollout: nullable, backfill, проверка, ограничение. Для RunPython работаю с исторической моделью. В приложении учитываю промежуточные версии старого и нового кода.

## Критерии хорошего ответа

- Файл операций
- Граф зависимостей
- Применение к БД
- Промежуточная совместимая схема
- Подтверждённое заполнение старых строк
- Проверка перед ограничением

## Задача

В учебной базе создай две старые книги с разными названиями. Добавь после миграции обновление года одной книги, проверь другую на NULL и опиши, где в настоящем проекте разместить backfill с `apps.get_model`.

## Шпаргалка

- `makemigrations` создаёт файл, `migrate` применяет.
- Проверяй случай существующих строк, обратимость и совместимость версий кода.

## Источники

- [Django 5.2: Migrations](https://docs.djangoproject.com/en/5.2/topics/migrations/)
- [Django 5.2: Migration Operations](https://docs.djangoproject.com/en/5.2/ref/migration-operations/)
