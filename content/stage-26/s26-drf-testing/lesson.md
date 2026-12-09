# DRF testing

## Учебные цели

- Выбрать APIClient или APIRequestFactory в зависимости от проверяемой границы.
- Проверить ответ, отсутствие побочного эффекта и уровень доверия тестовой аутентификации.

## Теория

### Что это

Команда добавляет запись в журнал заявок. Тест должен проверить, что валидный POST сохраняет одну строку, ошибка поля не сохраняет строку, а чужая или анонимная операция отклоняется. В зависимости от границы можно использовать обычные модульные тесты, прямой вызов view или APIClient.

### Как работает

`APIClient` проходит URL resolution и middleware через тестовый Django-клиент. Передавай `format="json"`, чтобы проверить ожидаемый формат входа. Для проекта с БД используй `APITestCase` или принятые fixtures pytest-django с тестовой БД. Проверь данные и количество строк после ответа, а не только статус.

`APIRequestFactory` строит запрос для прямого вызова view. Такой тест быстрый, но не проверяет URLconf и весь request stack. `force_authenticate` подставляет пользователя и полезен для проверки разрешений. Чтобы проверить настоящий способ входа, используй его реальные тестовые credentials или login, отдельно проверь случай истечения или отсутствия авторизации. Для session authentication с CSRF учитывай, что тестовый клиент по умолчанию не включает проверку CSRF; явная настройка `enforce_csrf_checks=True` помогает проверить этот контракт.

### Важный нюанс / ограничение

Хорошая проверка 403 с `force_authenticate` подтверждает контроль доступа к действию, но не исправность парсинга токена, проверки подписи или session middleware. В тесте найди уровень, который нужен для утверждения, и назови его явно.

## Модель понимания

Заголовок и код ответа описывают внешний результат. Изменение хранилища показывает, что сервер действительно сделал или отказался делать. Проверяй оба.

## Что нужно знать на Junior

- APIClient проверяет транспортный контракт через маршруты.
- APIRequestFactory проверяет поведение выбранного view напрямую.
- Успешная и отказная ветви должны проверять состояние.

## Примеры кода

Запусти файл локально с Django 5.2 и DRF 3.16 (`python -m pip install "Django~=5.2.0" "djangorestframework~=3.16.0"`). Учебный Runner не включает Django и DRF. Для компактности вместо БД используется список. Для рабочей ручки проверяй изолированную тестовую БД.

```python
from django.conf import settings

settings.configure(ROOT_URLCONF=__name__, ALLOWED_HOSTS=["testserver"], REST_FRAMEWORK={"UNAUTHENTICATED_USER": None})
import django
django.setup()

from django.urls import path
from rest_framework import serializers, status
from rest_framework.response import Response
from rest_framework.test import APIClient
from rest_framework.views import APIView

created = []

class TicketInput(serializers.Serializer):
    title = serializers.CharField(max_length=40)

class TicketView(APIView):
    def post(self, request):
        serializer = TicketInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        row = {"id": len(created) + 1, **serializer.validated_data}
        created.append(row)
        return Response(row, status=status.HTTP_201_CREATED)

urlpatterns = [path("tickets/", TicketView.as_view())]
client = APIClient()
ok = client.post("/tickets/", {"title": "Исправить тест"}, format="json")
assert ok.status_code == 201 and len(created) == 1
bad = client.post("/tickets/", {"title": ""}, format="json")
assert bad.status_code == 400 and "title" in bad.json()
assert created == [{"id": 1, "title": "Исправить тест"}]
print("201 и одна запись, 400 и состояние без новых записей")
```

## Типичные ошибки

- Утверждать, что `force_authenticate` проверил реальный токен.
- Ограничиться `status_code == 400`, не заметив, что строка была добавлена до проверки.
- Тестировать production БД параметрами тестового клиента.

## Практика

У API-записи есть проверки `201`, `400` и `403`. В тесте 403 вызван через `force_authenticate` с пользователем без права. Какие утверждения проверены, если тест смотрит только статус? Что нужно добавить, чтобы проверить целостность и механизм входа?

<details>
<summary>Сверка рассуждения</summary>

Проверен отказ этого view для уже подставленного пользователя. Добавь проверку хранилища после 403, отдельно тестируй реальные тестовые credentials или безопасный тестовый session login для входа.

</details>

## Вопросы с собеседований

1. Как протестировать создание заявки в DRF?
2. Что подтверждает force_authenticate и что надо тестировать отдельно?

## Хорошие ответы

Использую APIClient и отдельную тестовую БД. Отправляю валидный JSON, проверяю 201, тело и строку. Для неверных данных проверяю 400, ключ поля и отсутствие новой строки. Для отказа доступа проверяю статус и отсутствие изменений.

Подставленный пользователь проходит тестовую границу без штатного протокола. Проверяю ownership или роль таким тестом. Отдельно отправляю действительные и недействительные тестовые credentials, чтобы проверить механизм authentication.

## Критерии хорошего ответа

- Успех и отказ
- Проверка ответа и состояния
- Изолированные тестовые данные
- Подстановка пользователя
- Отдельная проверка выбранного способа входа

## Задача

Добавь тест на отсутствие поля title, затем поменяй порядок действий в учебном view, чтобы запись происходила ошибочно до валидации. Убедись, что проверка состояния на невалидном запросе поймает это изменение. Верни правильный порядок.

## Шпаргалка

- Статус, тело и побочный эффект проверяются отдельно.
- force_authenticate полезен для разрешений, реальную authentication проверяй отдельно.

## Источники

- [DRF: Testing](https://www.django-rest-framework.org/api-guide/testing/)
- [Django 5.2: Testing tools](https://docs.djangoproject.com/en/5.2/topics/testing/tools/)
