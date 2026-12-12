# Django project/app mental model

Каталог уже написан, а запрос к книге возвращает 404. Где искать ошибку, если до кода книги дело даже не дошло?

## Учебные цели

- Различать конфигурацию Django-проекта и приложение со своей областью ответственности.
- Проследить запрос от корневого URLconf через app URLconf до view.

## Теория

### Что это

Магазину нужны каталог и корзина. Проект Django (`project`) собирает настройки и подключает приложения. Приложение (`app`) отвечает за одну часть продукта, например каталог. Чтобы запрос дошёл до кода каталога, нужна ещё карта адресов — `URLconf`. В ней путь связан с обработчиком (`view`), который вернёт ответ.

### Как работает

1. В полноценном проекте `django-admin startproject store` создаёт папку `store` с конфигурационным пакетом и точкой входа `manage.py`. Для примера ниже эти команды выполнять не нужно.
2. Из папки с `manage.py` команда `python manage.py startapp catalog` создаёт пакет приложения. В настройку `INSTALLED_APPS` добавляют его конфигурацию (`AppConfig`), чтобы Django загружал приложение, модели и миграции.
3. Корневой `urlpatterns` передаёт префикс `/catalog/` app URLconf через `include()`. Внутри приложения путь `books/<int:book_id>/` выбирает view и передаёт число `book_id`.
4. Django передаёт найденному обработчику запрос и параметры пути. Промежуточные обработчики (middleware) могут проверять запрос и менять ответ. Маршрут ищет отдельный компонент — URL resolver.

### Важный нюанс / ограничение

Регистрация AppConfig сама по себе не добавляет URL. И наоборот, включение URLconf позволяет вызвать простую функцию view, но не регистрирует модели и миграции. Закрытый или публичный доступ определяют настройки и проверка разрешений, а не имя приложения.

## Модель понимания

Конфигурация проекта собирает приложения и инфраструктуру. URLconf распределяет входящие HTTP-запросы. Модели, формы, view и миграции остаются рядом с функцией продукта, которой они принадлежат.

## Что нужно знать на Junior

- Роли `settings.py`, `INSTALLED_APPS`, `ROOT_URLCONF` и `include()`.
- Встроенный `int` converter возвращает Python `int`, а несовпавший путь приводит к 404.

## Примеры кода

### Один файл вместо проекта

Встроенный Runner не содержит Django. Создай отдельное окружение Python 3.12 в пустой папке. Команды ниже для Linux и macOS.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install Django==5.2.20
```

Сохрани блок в `example.py` и запусти `python example.py`. Каждый следующий пример запускай отдельным процессом. `settings.configure()` задаёт настройки один раз, а `django.setup()` подготавливает приложение. Сервер не нужен. `Client` передаёт запрос Django прямо в процессе. До запуска реши, какой из двух путей пройдёт через оба правила.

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
book = client.get("/catalog/books/42/")
bad_path = client.get("/catalog/books/abc/")
assert book.status_code == 200 and book.json() == {"book_id": 42}
assert bad_path.status_code == 404
print(book.status_code, book.json(), bad_path.status_code)
```

Получится `200 {'book_id': 42} 404`. Корень забирает `catalog/`, а `include` передаёт дальше `books/42/`. Число 42 подходит под `<int:book_id>`, и функция получает целое число. Для `abc` маршрут не найден. В этом примере успешный ответ доказывает лишь разбор пути. В 26.8 проверишь ещё и наличие книги.

## Типичные ошибки

- Считать, что `INSTALLED_APPS` сам подключает URL для каталога.
- Дублировать префикс `catalog/` и в корневом, и в app URLconf. Итоговый путь получится `/catalog/catalog/…`.

## Практика

Корень содержит `path("api/", include(catalog_urls))`, а приложение — `path("books/<int:book_id>/", book_detail)`. Какие из `/api/books/1/`, `/books/1/` и `/api/books/one/` попадут в view? Назови тип аргумента.

<details>
<summary>Подсказка</summary>

Вычеркни в каждом пути совпавший префикс. Что останется для второго правила?

</details>

<details>
<summary>Сверка рассуждения</summary>

Только `/api/books/1/` совпадает по префиксу и конвертеру. View получает целое `1`. Второй путь пропускает префикс, третий не проходит `int`.

</details>

## Вопросы с собеседований

1. Чем Django project отличается от app и как запрос находит view?
2. Может ли простой view работать до добавления app в INSTALLED_APPS?

## Хорошие ответы

**Ответ Junior.** Проект задаёт настройки и корневой URLconf. Приложение отвечает за каталог. Корень сопоставляет префикс, `include` передаёт оставшийся путь приложению, и Django вызывает найденный обработчик.

**Follow-up.** Простую функцию можно подключить к URL без регистрации приложения. Для загрузки его моделей и миграций добавлю приложение в `INSTALLED_APPS`.

## Критерии хорошего ответа

- Настройки и корневой URLconf проекта
- App отвечает за отдельную область
- include передаёт остаток пути
- Раздельные границы URL и реестра приложений

## Задача

Подключи в примере `cart_urls` по префиксу `/cart/` и добавь detail view `items/<int:item_id>/`. Подтверди отдельными запросами ID из каталога и корзины, несовпавший путь и отсутствие перекрёстной маршрутизации.

## Шпаргалка

- Project собирает настройки и приложения.
- `include()` передаёт остаток пути следующему URLconf.

Далее выясним, как один и тот же проект получает разные настройки при запуске.

## Источники

- [Django 5.2: Applications](https://docs.djangoproject.com/en/5.2/ref/applications/)
- [Django 5.2: URL dispatcher](https://docs.djangoproject.com/en/5.2/topics/http/urls/)
