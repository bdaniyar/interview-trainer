# Django project/app mental model

## Учебные цели

- Различать конфигурацию Django-проекта и приложение со своей областью ответственности.
- Проследить запрос от корневого URLconf через app URLconf до view.

## Теория

### Что это

У интернет-магазина появились каталог и корзина. Django project задаёт настройки запуска, базу, middleware, список приложений и корневой URLconf. Приложение (`app`) содержит код области продукта, например модели товаров и представления каталога. Один проект обычно подключает несколько приложений.

### Как работает

1. `django-admin startproject store` создаёт конфигурационный пакет и точку входа `manage.py`.
2. `python manage.py startapp catalog` создаёт пакет функциональности. В `INSTALLED_APPS` добавляют AppConfig, когда Django должен загружать приложение, его модели и миграции.
3. Корневой `urlpatterns` передаёт префикс `/catalog/` app URLconf через `include()`. Внутри приложения путь `books/<int:book_id>/` выбирает view и передаёт число `book_id`.
4. View получает `request`, читает модель или вызывает сервис и возвращает ответ. Middleware оборачивает обработку запроса и ответа, а решение, какой view вызвать, принимает URL resolver.

### Важный нюанс / ограничение

Регистрация AppConfig сама по себе не добавляет URL. И наоборот, включение URLconf позволяет вызвать простую функцию view, но не регистрирует модели и миграции. Закрытый или публичный доступ определяют настройки и проверка разрешений, а не имя приложения.

## Модель понимания

Конфигурация проекта собирает приложения и инфраструктуру. URLconf распределяет входящие HTTP-запросы. Модели, формы, view и миграции остаются рядом с функцией продукта, которой они принадлежат.

## Что нужно знать на Junior

- Роли `settings.py`, `INSTALLED_APPS`, `ROOT_URLCONF` и `include()`.
- Встроенный `int` converter возвращает Python `int`, а несовпавший путь приводит к 404.

## Примеры кода

Запусти файл локально в Python-окружении с Django 5.2 (`python -m pip install "Django~=5.2.0"`). Учебный Python Runner не включает Django. Пример сворачивает конфигурацию в один файл. В проекте каталог объявил бы свой `catalog/urls.py`.

```python
from django.conf import settings

settings.configure(ROOT_URLCONF=__name__, SECRET_KEY="lesson-only", ALLOWED_HOSTS=["testserver"])
import django
django.setup()

from django.http import JsonResponse
from django.test import Client
from django.urls import include, path

def book_detail(request, book_id: int):
    return JsonResponse({"book_id": book_id})

catalog_urls = [path("books/<int:book_id>/", book_detail, name="book-detail")]
urlpatterns = [path("catalog/", include(catalog_urls))]

client = Client()
assert client.get("/catalog/books/42/").json() == {"book_id": 42}
assert client.get("/catalog/books/abc/").status_code == 404
print("Числовой путь обработан, нечисловой отклонён")
```

## Типичные ошибки

- Считать, что `INSTALLED_APPS` сам подключает URL для каталога.
- Дублировать префикс `catalog/` и в корневом, и в app URLconf. Итоговый путь получится `/catalog/catalog/…`.

## Практика

Корень содержит `path("api/", include(catalog_urls))`, а приложение — `path("books/<int:book_id>/", book_detail)`. Какие из `/api/books/1/`, `/books/1/` и `/api/books/one/` попадут в view? Назови тип аргумента.

<details>
<summary>Сверка рассуждения</summary>

Только `/api/books/1/` совпадает по префиксу и конвертеру. View получает целое `1`. Второй путь пропускает префикс, третий не проходит `int`.

</details>

## Вопросы с собеседований

1. Чем Django project отличается от app и как запрос находит view?
2. Может ли простой view работать до добавления app в INSTALLED_APPS?

## Хорошие ответы

Проект выбирает настройки, подключённые приложения и корневой URLconf. App содержит функциональность, например каталог. Корень сопоставляет префикс, include передаёт оставшийся путь приложению, а router вызывает найденный view.

URL resolver может вызвать импортированную Python-функцию. Регистрация AppConfig нужна для загрузки моделей, миграций и соответствующих хуков. Для полного приложения обычно нужны оба шага.

## Критерии хорошего ответа

- Настройки и корневой URLconf проекта
- App отвечает за отдельную область
- include передаёт остаток пути
- Раздельные границы URL и реестра приложений

## Задача

Подключи в примере `cart_urls` по префиксу `/cart/` и добавь detail view `items/<int:item_id>/`. Подтверди отдельными запросами ID из каталога и корзины, несовпавший путь и отсутствие перекрёстной маршрутизации.

## Шпаргалка

- Project собирает настройки и приложения.
- URLconf расходует префикс через `include()`, затем ищет совпадение внутри приложения.

## Источники

- [Django 5.2: Applications](https://docs.djangoproject.com/en/5.2/ref/applications/)
- [Django 5.2: URL dispatcher](https://docs.djangoproject.com/en/5.2/topics/http/urls/)
