# FastAPI vs Django/DRF

## Учебные цели

- Обосновать выбор FastAPI или Django/DRF требованиями команды и продукта.
- Проверить, как оба фреймворка реализуют одинаковую проверку входного числа.

## Теория

### Что это

Одна команда делает сервис расчётов с внешними API и своим стеком хранения. Другая собирает операционный каталог с админкой, учётными записями и редакторами. Оба фреймворка умеют принимать JSON и валидировать данные. Выбор обычно определяется остальными компонентами продукта и тем, кто их поддерживает.

### Как работает

| Требование | Что проверить в FastAPI | Что проверить в Django/DRF |
| --- | --- | --- |
| Типизированный JSON API | Модели Pydantic, аннотации и автоматический OpenAPI | Поля DRF Serializer и настройка генерации схемы |
| Хранение, миграции и админка | Выбрать и соединить нужные компоненты | Django ORM, migrations и Django Admin поставляются в стандартном стеке |
| Пользователи и разрешения | Определить свою схему и проверить зависимости авторизации | Использовать Django auth и DRF authentication/permissions там, где подходит модель |
| Долгий сетевой I/O | Убедиться, что используемые клиенты и драйверы подходят для async | Проверить async-возможности каждого слоя; не считать любой DRF view асинхронным |

FastAPI может быть проще для отдельного typed API без встроенной административной части. Django/DRF может быстрее закрыть функции CRUD, работу персонала с записями и общее управление пользователями. У существующей команды совместимость с миграциями, моделью доступа и эксплуатацией часто важнее размера мини-примера. Производительность проверяется на одинаковых workloads, настройках БД и профиле нагрузки.

### Важный нюанс / ограничение

Ключевое слово `async` не делает синхронный клиент неблокирующим. Замеры через тестовый клиент годятся для проверки контракта; они не отвечают, какой runtime быстрее под production нагрузкой.

## Модель понимания

Сначала зафиксируй требования к веб-части и окружающей инфраструктуре. После этого сравни объём компонентов и поддержки для конкретной команды.

## Что нужно знать на Junior

- Что входят в Django и DRF и что нужно подключить в FastAPI отдельно.
- Модель API и схема валидации отличаются от модели хранения и доступа.
- Приводи измерение только с сопоставимой нагрузкой.

## Примеры кода

Для примера локально установи `Django~=5.2.0`, `djangorestframework~=3.16.0`, `fastapi==0.116.1` и `httpx==0.28.1`. Оба примера используют тестового клиента и ничего не пишут в базу.

```python
from django.conf import settings
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

settings.configure(ROOT_URLCONF=__name__, ALLOWED_HOSTS=["testserver"], REST_FRAMEWORK={"UNAUTHENTICATED_USER": None})
import django
django.setup()

from django.urls import path
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.test import APIClient
from rest_framework.views import APIView

class FastInput(BaseModel):
    quantity: int = Field(gt=0)

app = FastAPI()

@app.post("/estimate")
def estimate(data: FastInput):
    return {"total": data.quantity * 2}

class DjangoInput(serializers.Serializer):
    quantity = serializers.IntegerField(min_value=1)

class EstimateView(APIView):
    def post(self, request):
        serializer = DjangoInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response({"total": serializer.validated_data["quantity"] * 2})

urlpatterns = [path("estimate", EstimateView.as_view())]
fast, drf = TestClient(app), APIClient()
assert fast.post("/estimate", json={"quantity": 3}).json() == {"total": 6}
assert drf.post("/estimate", {"quantity": 3}, format="json").json() == {"total": 6}
assert fast.post("/estimate", json={"quantity": 0}).status_code == 422
assert drf.post("/estimate", {"quantity": 0}, format="json").status_code == 400
print("Один расчёт, оба отклоняют 0, статусы валидации различаются")
```

## Типичные ошибки

- Выбрать фреймворк по числу строк кода endpoint, не учтя админку, права и миграции.
- Перенести статус ошибки между API и считать контракт полностью сохранённым.
- Сравнить два несопоставимых профиля запроса и назвать это доказательством производительности.

## Практика

Команда из двух человек строит каталог. Нужны роли `editor` и `admin`, веб-админка и управление карточками каталога. Отдельная команда делает JSON-API потокового ответа со своей БД и проверенной системой доступа. Какой вариант исследуешь первым для каждого, и что ещё нужно проверить?

<details>
<summary>Сверка рассуждения</summary>

Для каталога стоит начать с Django/DRF и проверить, закрывает ли Django Admin требуемые действия и права. Для typed streaming сервиса FastAPI может упростить сборку API, но проверяй поддерживаемые контракты потоков, совместимость клиентов и стоимость поддержки.

</details>

## Вопросы с собеседований

1. По каким требованиям выбирать FastAPI или Django/DRF?
2. Одинаковая проверка числа в двух фреймворках означает идентичный HTTP API?

## Хорошие ответы

FastAPI удобно собирает typed JSON API в выбранном стеке. Django/DRF даёт ORM, migrations, стандартную админку и auth. Для проекта выбираю решение с учётом имеющейся инфраструктуры, навыков команды и измеряемого сценария нагрузки.

У обоих можно задать quantity больше нуля. Дефолтная обработка FastAPI и DRF даёт разные статусы ошибок и структуру. Если нужна замена implementation, зафиксирую прежний контракт API и проверю граничные примеры у обеих реализаций.

## Критерии хорошего ответа

- Требования продукта
- Состав каждого стека
- Компромисс команды и сопровождения
- Валидация бизнес-значения
- Статус и тело проверяются отдельно

## Задача

Обнови демо так, чтобы оба endpoint принимали `quantity` от 1 до 50. Добавь тесты 1, 50 и 51 для каждого и отдельно опиши, что потребуется унифицировать, если клиент ожидает одинаковые ошибки.

## Шпаргалка

- Сравнивать нужно целевой продукт и процессы команды.
- Тот же бизнес-контракт может сопровождаться разными HTTP-статусами и формой ошибок по умолчанию.

## Источники

- [FastAPI: Features](https://fastapi.tiangolo.com/features/)
- [Django 5.2: The Django admin site](https://docs.djangoproject.com/en/5.2/ref/contrib/admin/)
- [Django 5.2: Asynchronous support](https://docs.djangoproject.com/en/5.2/topics/async/)
- [DRF: Serializers](https://www.django-rest-framework.org/api-guide/serializers/)
