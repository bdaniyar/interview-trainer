# DRF exception/response flow

## Учебные цели

- Различать исключение, объект DRF Response и финальный HTTP-ответ.
- Преобразовать известную ошибку в согласованный формат, сохранив её статус и заголовки.

## Теория

### Что это

При создании заявки клиент передал некорректный приоритет, а при чтении указал отсутствующий ID. Клиенту нужен предсказуемый код и структура ошибки, разработчику — внутренние детали сбоя только в журнале.

### Как работает

`APIView` инициализирует DRF Request, запускает проверки и вызывает действие. Исключения из этого конвейера могут попасть в `handle_exception()` и настроенный exception handler. Стандартный handler обслуживает `APIException`, Django `Http404` и `PermissionDenied` и возвращает DRF Response. Сериализатор с `is_valid(raise_exception=True)` поднимает `ValidationError`, поэтому его ошибки полей проходят через тот же путь.

Через `REST_FRAMEWORK["EXCEPTION_HANDLER"]` можно добавить собственный формат. Сначала вызови стандартный обработчик. Если он вернул Response, измени его `.data` или оставь его как есть. Так сохранятся статус и заголовки, например `Retry-After` у throttling. Если вернул `None`, верни `None` и здесь: неожиданная ошибка должна попасть в обычную обработку 500. После выбора объекта Response renderer формирует JSON или другое согласованное представление.

### Важный нюанс / ограничение

Ответ, который view уже вернул вручную, не был выброшенным исключением и не проходит через exception handler. Для единого контракта отдельно проверяй такие ветви или выдавай предусмотренные исключения. Не пересылай traceback, внутренние идентификаторы секретов и сообщения неизвестных исключений в HTTP-ответе.

## Модель понимания

Различай ошибку внутри сервера, договорённый HTTP-статус и форму тела. Изменение JSON-представления не должно подменять причину отказа и транспортные заголовки.

## Что нужно знать на Junior

- Когда `ValidationError`, `NotFound` и `Throttled` превращаются в Response.
- Почему неизвестное исключение нельзя превращать в 400.
- Какого пути не касается обработчик брошенных исключений.

## Примеры кода

Запусти файл локально с Django 5.2 и DRF 3.16 (`python -m pip install "Django~=5.2.0" "djangorestframework~=3.16.0"`). Учебный Runner не включает Django и DRF. Пример вызывает APIView через APIRequestFactory и проверяет 400, 429 и Retry-After.

```python
from django.conf import settings

settings.configure(
    USE_I18N=False,
    REST_FRAMEWORK={"UNAUTHENTICATED_USER": None, "EXCEPTION_HANDLER": "__main__.wrap_error"},
)
import django
django.setup()

from rest_framework.exceptions import Throttled, ValidationError
from rest_framework.test import APIRequestFactory
from rest_framework.views import APIView, exception_handler

def wrap_error(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        response.data = {"error": response.data}
    return response

class TicketView(APIView):
    def post(self, request):
        if request.data.get("wait"):
            raise Throttled(wait=8)
        raise ValidationError({"priority": ["Недопустимое значение"]})

caller = APIRequestFactory()
view = TicketView.as_view()
invalid = view(caller.post("/tickets/", {"priority": 0}, format="json"))
throttled = view(caller.post("/tickets/", {"wait": True}, format="json"))
assert invalid.status_code == 400 and "priority" in invalid.data["error"]
assert throttled.status_code == 429 and throttled.headers["Retry-After"] == "8"
assert wrap_error(RuntimeError("internal"), {}) is None
print(invalid.status_code, throttled.status_code, throttled.headers["Retry-After"])
```

## Типичные ошибки

- В обработчике ошибок заворачивать все исключения в 400, включая недоступность зависимости.
- Построить новый Response только по полям JSON, потеряв Retry-After или WWW-Authenticate.
- Оборачивать внутреннее сообщение RuntimeError и возвращать его клиенту.

## Практика

Одна ветка вызывает `raise ValidationError({"quantity": ["Минимум один"]})`, другая возвращает `Response({"message": "неверно"}, status=400)`. Какая пройдёт через `wrap_error` из примера? Что должно остаться у ответа 429?

<details>
<summary>Сверка рассуждения</summary>

Обёртка сработает для выброшенного ValidationError. Возвращённый вручную Response передастся дальше без неё. У 429 должен сохраниться исходный статус и заголовок Retry-After, если штатный ответ его выставил.

</details>

## Вопросы с собеседований

1. Как изменить формат ошибок DRF и сохранить HTTP-семантику?
2. Пройдёт ли вручную возвращённый Response(status=400) через exception handler?

## Хорошие ответы

Штатный обработчик превращает известные исключения в Response со статусом и заголовками. Оборачиваю его data и возвращаю тот же объект. При неизвестном сбое штатный handler возвращает None, я сохраняю этот путь к 500.

Обработчик нужен для exceptions, перехваченных в DRF view. Вручную возвращённый Response продолжит обычный pipeline. Согласованный контракт для этой ветки нужно обеспечить отдельно.

## Критерии хорошего ответа

- Делегирование стандартному обработчику
- Сохранение статуса и заголовков
- Неизвестные исключения остаются 500
- Различие exception и Response
- Проверка формата обоих путей

## Задача

Добавь тестовую ветку `raise NotFound` и проверь обёрнутое тело со статусом 404. Затем добавь возвращаемый вручную 400 и сравни формат. Объясни, как сохранить договорённый формат в обоих случаях.

## Шпаргалка

- Exception handler обрабатывает исключения. Формат тела выбирай отдельно от HTTP-статуса.
- Делегируй штатному обработчику и сохраняй выданные им transport headers.

## Источники

- [DRF: Exceptions](https://www.django-rest-framework.org/api-guide/exceptions/)
- [DRF: Responses](https://www.django-rest-framework.org/api-guide/responses/)
