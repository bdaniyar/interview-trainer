# DRF testing

Клиент увидел 400 и исправил название заявки. Менеджер открыл журнал и нашёл две записи, одну с пустым названием. Как поймать такую ошибку, если проверка HTTP-статуса проходит?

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

Запусти `python example.py` в локальном окружении 26.7 (Django 5.2.20, DRF 3.16.1). Встроенный Runner не содержит этих библиотек. Записывать заявки разрешено сотрудникам с признаком `is_staff`. Две тестовые личности подставим через `force_authenticate` как в 26.9. Список `created` заменяет хранилище только на время процесса. Так можно проверить порядок действий, а для проверки транзакций понадобится изолированная тестовая БД.

```python
from types import SimpleNamespace
from django.conf import settings

settings.configure(ROOT_URLCONF=__name__, ALLOWED_HOSTS=["testserver"], REST_FRAMEWORK={"UNAUTHENTICATED_USER": None})
import django
django.setup()

from django.urls import path
from rest_framework import serializers, status
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.test import APIClient
from rest_framework.views import APIView

created = []

class TicketInput(serializers.Serializer):
    title = serializers.CharField(max_length=40)

class TicketView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        serializer = TicketInput(data=request.data)
        serializer.is_valid(raise_exception=True)
        row = {"id": len(created) + 1, **serializer.validated_data}
        created.append(row)
        return Response(row, status=status.HTTP_201_CREATED)

urlpatterns = [path("tickets/", TicketView.as_view())]
client = APIClient()
client.force_authenticate(user=SimpleNamespace(is_staff=True, is_authenticated=True))
ok = client.post("/tickets/", {"title": "Исправить тест"}, format="json")
expected = {"id": 1, "title": "Исправить тест"}
assert ok.status_code == 201 and ok.json() == expected and created == [expected]
bad = client.post("/tickets/", {"title": ""}, format="json")
assert bad.status_code == 400 and "title" in bad.json()
assert created == [expected]
client.force_authenticate(user=SimpleNamespace(is_staff=False, is_authenticated=True))
denied = client.post("/tickets/", {"title": "Лишняя запись"}, format="json")
assert denied.status_code == 403 and created == [expected]
print(ok.status_code, bad.status_code, denied.status_code, len(created))
```

Ожидается `201 400 403 1`. Первая заявка проходит проверку прав и полей, после чего появляется в журнале. Вторая останавливается внутри `is_valid`. Третья содержит допустимый заголовок, но `IsAdminUser` останавливает запрос до `post`. Мы сравниваем весь список после каждого отказа. Даже замена первой строки без изменения длины будет заметна.

## Типичные ошибки

- Утверждать, что `force_authenticate` проверил реальный токен.
- Ограничиться `status_code == 400`, не заметив, что строка была добавлена до проверки.
- Тестировать production БД параметрами тестового клиента.

## Практика

У API-записи есть проверки `201`, `400` и `403`. В тесте 403 вызван через `force_authenticate` с пользователем без права. Какие утверждения проверены, если тест смотрит только статус? Что нужно добавить, чтобы проверить целостность и механизм входа?

<details>
<summary>Подсказка</summary>

Смог бы тест со сравнением только статуса заметить лишнюю запись? Кто установил пользователя для этого запроса?

</details>

<details>
<summary>Сверка рассуждения</summary>

Проверен отказ этого view для уже подставленного пользователя. Добавь проверку хранилища после 403, отдельно тестируй реальные тестовые credentials или безопасный тестовый session login для входа.

</details>

## Вопросы с собеседований

1. Как протестировать создание заявки в DRF?
2. Что подтверждает force_authenticate и что надо тестировать отдельно?

## Хорошие ответы

**Ответ Junior.** Использую `APIClient` и отдельную тестовую БД. Для допустимого JSON проверяю 201, тело и строку в БД. Для ошибки поля и отказа доступа сверяю статус и отсутствие изменений.

**Follow-up.** Подставленный пользователь позволяет проверить роль. Способ входа вынесу в отдельный тест с синтетическими учётными данными.

## Критерии хорошего ответа

- Успех и отказ
- Проверка ответа и состояния
- Изолированные тестовые данные
- Подстановка пользователя
- Отдельная проверка выбранного способа входа

## Задача

До переключения на пользователя без прав отправь пустой объект `{}`. Проверь 400, ошибку `title` и прежний список. В локальной копии попробуй ошибочно записывать исходные данные перед проверкой полей. Убедись, что тест замечает лишнюю запись даже при правильном статусе, затем верни исходный порядок. В 26.13 сравним, как два фреймворка сообщают клиенту об одном и том же нарушении.

## Шпаргалка

- Статус, тело и побочный эффект проверяются отдельно.
- force_authenticate полезен для разрешений, реальную authentication проверяй отдельно.

## Источники

- [DRF: Testing](https://www.django-rest-framework.org/api-guide/testing/)
- [Django 5.2: Testing tools](https://docs.djangoproject.com/en/5.2/topics/testing/tools/)
