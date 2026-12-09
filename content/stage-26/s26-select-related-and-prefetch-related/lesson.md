# `select_related` and `prefetch_related`

## Учебные цели

- Увидеть проблему N+1 и измерить её через счётчик запросов.
- Применить JOIN для одиночного FK и пакетную загрузку для коллекции.

## Теория

### Что это

API списка книг показывает название автора и отзывы. При обычном запросе список книг загружается одним SELECT, а первое обращение к `book.author` может сделать ещё один SELECT для каждой книги. Отдельные обращения к `book.reviews.all()` добавляют запросы на коллекции.

### Как работает

`select_related("author")` добавляет SQL JOIN и получает одиночного автора вместе с книгой. Метод подходит для ForeignKey и OneToOne. Прямой JOIN коллекции размножил бы строки книг, поэтому `prefetch_related("reviews")` отдельно загружает связанные отзывы и сопоставляет их в Python с уже полученными книгами.

На трёх книгах в демонстрации без оптимизации получается 7 запросов: список, три автора и три обращения к отзывам. С двумя оптимизациями остаются 2: книги плюс авторы одним JOIN и все отзывы одним запросом.

### Важный нюанс / ограничение

После `prefetch_related("reviews")` используйте `book.reviews.all()` для заполненного кэша. `book.reviews.filter(approved=True)` строит другой запрос. Для таких данных можно настроить `Prefetch` с отфильтрованным QuerySet и `to_attr`. Слишком большая выборка коллекций увеличивает потребление памяти, поэтому сначала выдели страницу и измерь план и объём результата.

## Модель понимания

Один объект рядом с каждой строкой подходит для JOIN. Переменное число объектов на строку удобно собрать второй выборкой и разложить по ключам.

## Что нужно знать на Junior

- N+1 возникает при ленивом доступе к связи внутри цикла.
- Разница подходов для FK и обратной коллекции.
- Тестировать число запросов вместе с фактическим содержимым ответа.

## Примеры кода

Запусти файл локально в Python-окружении с Django 5.2 (`python -m pip install "Django~=5.2.0"`). Учебный Python Runner не включает Django. Здесь SQLite в памяти и `CaptureQueriesContext` для чтений одного списка.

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

## Типичные ошибки

- Добавить `select_related()` без параметров и получить лишние JOIN в большой модели.
- Посчитать оптимизацию по одному объекту, где рост числа запросов ещё незаметен.
- После загрузки коллекции заново фильтровать её в цикле и снова получать N запросов.

## Практика

В примере оставь `select_related("author")`, но убери загрузку отзывов. Сколько запросов понадобится, чтобы сформировать список из трёх книг? Проверь число локально.

<details>
<summary>Сверка рассуждения</summary>

Один запрос на книги и авторов вместе и три запроса на отзывы, всего четыре.

</details>

## Вопросы с собеседований

1. Как устранить N+1 у книг с автором и коллекцией отзывов?
2. Почему фильтрация book.reviews после prefetch может вернуть N+1?

## Хорошие ответы

Сначала измеряю запросы на нескольких книгах. Для author использую select_related, для reviews — prefetch_related. Django получает книги и авторов одним запросом и сопоставляет отзывы из второго запроса в Python.

Обычный prefetch помогает related manager получить все заранее загруженные отзывы. filter создаёт новый QuerySet. Если представлению нужны только одобренные отзывы, загружу их через Prefetch с нужным фильтром и использую to_attr.

## Критерии хорошего ответа

- Одиночная и множественная связь
- JOIN и пакетное чтение
- Измерение на нескольких строках
- Кэш загруженного набора
- filter меняет запрос
- Prefetch с QuerySet

## Задача

Добавь книге без отзывов отдельного автора. Сравни количество и одинаковость результатов для прямого и оптимизированного QuerySet. Затем вызови `book.reviews.filter(body="Хорошая книга")` внутри цикла и проверь, как изменится число запросов.

## Шпаргалка

- `select_related` выполняет JOIN одиночных связей.
- `prefetch_related` добавляет пакетный запрос для коллекции.
- Проверь запросы на нескольких строках и на тех вызовах related manager, которые делает представление.

## Источники

- [Django 5.2: select_related](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#select-related)
- [Django 5.2: prefetch_related](https://docs.djangoproject.com/en/5.2/ref/models/querysets/#prefetch-related)
