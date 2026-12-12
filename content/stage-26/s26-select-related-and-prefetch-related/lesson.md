# `select_related` and `prefetch_related`

## Учебные цели

- Увидеть проблему N+1 и измерить её через счётчик запросов.
- Применить JOIN для одиночного FK и пакетную загрузку для коллекции.

## Теория

### Что это

После 26.4 легко получить список книг одним запросом. Но API показывает ещё имя автора и отзывы. В цикле первое обращение к `book.author` может вызвать отдельный SELECT для каждой книги. Один запрос за списком и ещё N за авторами называют **N+1**. Если так же загружать отзывы, получится уже `1 + 2N`.

### Как работает

`select_related("author")` добавляет SQL JOIN и получает одиночного автора вместе с книгой. Метод подходит для ForeignKey и OneToOne. Прямой JOIN коллекции размножил бы строки книг, поэтому `prefetch_related("reviews")` отдельно загружает связанные отзывы и сопоставляет их в Python с уже полученными книгами.

На трёх книгах в демонстрации без оптимизации получается 7 запросов: список, три автора и три обращения к отзывам. С двумя оптимизациями остаются 2: книги плюс авторы одним JOIN и все отзывы одним запросом.

### Важный нюанс / ограничение

После `prefetch_related("reviews")` обращение `book.reviews.all()` читает уже загруженные отзывы. Вызов `book.reviews.filter(body="Хорошая книга")` строит другой запрос. Если заранее нужен только такой набор, можно настроить `Prefetch` с фильтром и сохранить результат в отдельном атрибуте через `to_attr`. Большие коллекции требуют памяти, поэтому сначала ограничь страницу.

## Модель понимания

Один объект рядом с каждой строкой подходит для JOIN. Переменное число объектов на строку удобно собрать второй выборкой и разложить по ключам.

## Что нужно знать на Junior

- N+1 возникает при ленивом доступе к связи внутри цикла.
- Разница подходов для FK и обратной коллекции.
- Тестировать число запросов вместе с фактическим содержимым ответа.

## Примеры кода

Запусти `python example.py` в локальном окружении 26.1 (Python 3.12, `Django==5.2.20`). Встроенный Runner не содержит Django. Здесь SQLite в памяти. `CaptureQueriesContext` считает команды к базе только внутри блока `with`. Создание таблиц и записей останется за его пределами.

```python
from django.conf import settings

settings.configure(DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}})
import django
django.setup()

from django.db import connection, models
from django.test.utils import CaptureQueriesContext

class Author(models.Model):
    name = models.CharField(max_length=50)
    class Meta:
        app_label = "demo"

class Book(models.Model):
    author = models.ForeignKey(Author, on_delete=models.CASCADE)
    class Meta:
        app_label = "demo"

class Review(models.Model):
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="reviews")
    body = models.CharField(max_length=80)
    class Meta:
        app_label = "demo"

with connection.schema_editor() as editor:
    for model in (Author, Book, Review):
        editor.create_model(model)
for name in ("Ли", "Нур", "Мая"):
    book = Book.objects.create(author=Author.objects.create(name=name))
    Review.objects.create(book=book, body="Хорошая книга")

def serialize(queryset):
    with CaptureQueriesContext(connection) as queries:
        rows = [(book.author.name, [note.body for note in book.reviews.all()]) for book in queryset]
    return rows, len(queries)

plain, plain_count = serialize(Book.objects.order_by("pk"))
eager, eager_count = serialize(Book.objects.order_by("pk").select_related("author").prefetch_related("reviews"))
assert plain == eager
assert (plain_count, eager_count) == (7, 2)
print(f"{plain_count} запросов → {eager_count}")
```

Вывод — `7 запросов → 2`. Сначала `plain == eager` проверяет, что ни один автор или отзыв не потерялся. Затем сравниваются числа запросов. Два запроса без правильных данных не были бы улучшением.

## Типичные ошибки

- Добавить `select_related()` без параметров и получить лишние JOIN в большой модели.
- Посчитать оптимизацию по одному объекту, где рост числа запросов ещё незаметен.
- После загрузки коллекции заново фильтровать её в цикле и снова получать N запросов.

## Практика

В конце файла добавь третий вызов `serialize`, оставив только `select_related("author")`. Сколько запросов понадобится для трёх книг? Проверь число и равенство строк с `plain`. Исходные проверки двух других вариантов оставь на месте.

<details>
<summary>Подсказка</summary>

Сколько раз внутри цикла вызывается `reviews.all()`? Подумай, есть ли в этот момент загруженная коллекция для каждой книги.

</details>

<details>
<summary>Сверка рассуждения</summary>

Один запрос на книги и авторов вместе и три запроса на отзывы, всего четыре.

</details>

## Вопросы с собеседований

1. Как устранить N+1 у книг с автором и коллекцией отзывов?
2. Почему фильтрация book.reviews после prefetch может вернуть N+1?

## Хорошие ответы

**Ответ Junior.** Сравниваю содержимое и число запросов на нескольких книгах. `select_related` получает автора вместе с книгой. `prefetch_related` собирает отзывы вторым запросом и связывает их с книгами в Python.

**Follow-up.** `filter` создаёт новый QuerySet. Если представлению нужны только отобранные отзывы, загружу их через `Prefetch` с нужным фильтром и использую `to_attr`.

## Критерии хорошего ответа

- Одиночная и множественная связь
- JOIN и пакетное чтение
- Измерение на нескольких строках
- Кэш загруженного набора
- filter меняет запрос
- Prefetch с QuerySet

## Задача

После исходных проверок создай четвёртую книгу с новым автором и без отзывов. Повтори обе выборки. Сравни число запросов и проверь, что последняя книга видна с пустым списком. Затем в копии `serialize` замени `book.reviews.all()` на `book.reviews.filter(body="Хорошая книга")`. Измерь число запросов на новой выборке с обеими оптимизациями.

<details>
<summary>Сверить измерения</summary>

Без оптимизации получаем 9 запросов, с обеими оптимизациями 2. Если заново фильтровать отзывы по каждой книге, к двум запросам добавятся ещё четыре. Итого 6, даже когда у последней книги нет отзывов.

</details>

## Шпаргалка

- `select_related` выполняет JOIN одиночных связей.
- `prefetch_related` добавляет пакетный запрос для коллекции.
- Проверь запросы на нескольких строках и на тех вызовах related manager, которые делает представление.

В 26.7 от чтения перейдём к проверке входных полей API. Настраивать административную панель для этого не требуется.

## Источники

- [Django 5.2: select_related](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#select-related)
- [Django 5.2: prefetch_related](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#prefetch-related)
