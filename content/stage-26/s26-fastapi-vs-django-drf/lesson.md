# FastAPI vs Django/DRF

Нужно перенести расчёт стоимости из одного API в другой. Оба верно считают цену трёх единиц товара. Можно ли переключить клиента, если он подсвечивает ошибки формы по данным из ответа?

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

- Что входит в Django и DRF и что нужно подключить в FastAPI отдельно.
- Модель API и схема валидации отличаются от модели хранения и доступа.
- Приводи измерение только с сопоставимой нагрузкой.

## Примеры кода

Дополни локальное окружение 26.7 (Python 3.12, Django 5.2.20, DRF 3.16.1) командой `python -m pip install fastapi==0.116.1 httpx==0.28.1 pydantic==2.11.7`. Сохрани блок в `example.py`, запусти `python example.py`. Используются тестовые клиенты без сервера и базы. Во встроенном Runner нет Django и DRF.

Один товар стоит две единицы. Сначала проверь расчёт для трёх товаров. Затем, как в 26.12, сравни статус и тело ответа на ошибку.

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

def compare(quantity):
    data = {"quantity": quantity}
    return fast.post("/estimate", json=data), drf.post("/estimate", data, format="json")

left, right = compare(3)
assert left.status_code == right.status_code == 200
assert left.json() == right.json() == {"total": 6}
print(left.json(), right.json())
left, right = compare(0)
assert left.status_code == 422 and left.json()["detail"][0]["loc"][-1] == "quantity"
assert right.status_code == 400 and "quantity" in right.json()
print(left.status_code, list(left.json()), right.status_code, list(right.json()))
```

В первой строке получатся два одинаковых словаря `{'total': 6}`. Во второй — `422 ['detail'] 400 ['quantity']`. При нуле вычисление даже не начинается. В FastAPI имя поля лежит в пути ошибки внутри `detail`. В DRF имя поля — ключ словаря. Клиенту, который читает только `detail`, потребуется согласованный формат.

## Типичные ошибки

- Выбрать фреймворк по числу строк кода endpoint, не учтя админку, права и миграции.
- Перенести статус ошибки между API и считать контракт полностью сохранённым.
- Сравнить два несопоставимых профиля запроса и назвать это доказательством производительности.

## Практика

Команда из двух человек строит каталог. Нужны роли `editor` и `admin`, веб-админка и управление карточками каталога. Отдельная команда делает JSON-API потокового ответа со своей БД и проверенной системой доступа. Какой вариант исследуешь первым для каждого, и что ещё нужно проверить?

<details>
<summary>Подсказка</summary>

Составь для каждой команды список компонентов, которые уже готовы, и список тех, которые придётся написать и поддерживать.

</details>

<details>
<summary>Сверка рассуждения</summary>

Для каталога стоит начать с Django/DRF и проверить, закрывает ли Django Admin требуемые действия и права. Для typed streaming сервиса FastAPI может упростить сборку API, но проверяй поддерживаемые контракты потоков, совместимость клиентов и стоимость поддержки.

</details>

## Вопросы с собеседований

1. По каким требованиям выбирать FastAPI или Django/DRF?
2. Одинаковая проверка числа в двух фреймворках означает идентичный HTTP API?

## Хорошие ответы

**Ответ Junior.** Для JSON API в готовой инфраструктуре рассмотрю FastAPI. Если команде сразу нужны ORM, миграции, учётные записи и админка, оценю Django с DRF. Проверю покрытие требований и стоимость поддержки.

**Follow-up.** В обоих можно потребовать количество больше нуля, но клиенты получат разные ошибки. Перед заменой зафиксирую статусы, формат и допустимые типы входа.

## Критерии хорошего ответа

- Требования продукта
- Состав каждого стека
- Компромисс команды и сопровождения
- Валидация бизнес-значения
- Статус и тело проверяются отдельно

## Задача

Ограничь `quantity` диапазоном от 1 до 50. Проверь 1, 50 и 51 в обоих обработчиках. Затем предскажи и проверь результат `compare(True)`. Что произойдёт, если бизнес требует принимать только числа, без автоматического преобразования логических значений?

<details>
<summary>Сверить границы и тип входа</summary>

С `le=50` у `Field` и `max_value=50` у `IntegerField` оба API возвращают суммы 2 и 100, а 51 отклоняется. Для JSON `true` в этих версиях Pydantic по умолчанию преобразует значение в 1 и получается 200 с суммой 2. DRF отвечает 400. Добавь `strict=True` в `Field` и проверь снова. Теперь FastAPI вернёт 422. Отдельно договорись, допустима ли строка `"3"` в обоих API.

</details>

## Шпаргалка

- Сравнивать нужно целевой продукт и процессы команды.
- Тот же бизнес-контракт может сопровождаться разными HTTP-статусами и формой ошибок по умолчанию.

## Источники

- [FastAPI: Features](https://fastapi.tiangolo.com/features/)
- [Pydantic 2.11: строгая проверка поля](https://docs.pydantic.dev/2.11/concepts/strict_mode/#strict-mode-with-field)
- [Django 5.2: The Django admin site](https://docs.djangoproject.com/en/5.2/ref/contrib/admin/)
- [Django 5.2: Asynchronous support](https://docs.djangoproject.com/en/5.2/topics/async/)
- [DRF: Serializers](https://www.django-rest-framework.org/api-guide/serializers/)
