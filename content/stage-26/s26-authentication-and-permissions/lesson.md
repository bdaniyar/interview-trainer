# Authentication and permissions

## Учебные цели

- Разделить проверку личности, разрешение на вход в ручку и проверку объекта.
- Ограничить список, чтение и создание правилом владения.

## Теория

### Что это

В API заметок авторизованный пользователь должен видеть только свои записи. Authentication определяет, чей запрос. Permissions отвечают, разрешено ли это действие. Фильтрация QuerySet управляет набором объектов, которые доступны списку или поиску.

### Как работает

DRF сначала запускает настроенные authenticator-классы. На результате `request.user` и при необходимости `request.auth` работают `has_permission()` и обработчик. Классы по умолчанию задают в `REST_FRAMEWORK`, а `authentication_classes` и `permission_classes` на view позволяют их переопределить. Переопределение списка на классе не добавляет элементы к defaults автоматически.

Generic views для деталей вызывают `check_object_permissions()` при `get_object()`. В собственном view вызов должен быть явным. Для списка DRF не вызывает объектное разрешение на каждую строку: отфильтруй QuerySet по пользователю. Для создания объекта ещё нет, поэтому проверяй разрешение на действие и задавай владельца на сервере в `perform_create()` или в сервисе.

### Важный нюанс / ограничение

Разница между 401 и 403 для неаутентифицированного запроса зависит от выбранного authentication-класса и выдаваемого `WWW-Authenticate`. Для аутентифицированного пользователя отказ permission обычно даёт 403. Если поиск ограничен владельцем, чужая запись может не найтись и получить 404 согласно выбранному контракту.

## Модель понимания

Три вопроса на разных уровнях: кому принадлежит запрос, может ли он выполнять действие и входит ли объект в разрешённую область.

## Что нужно знать на Junior

- `IsAuthenticated` подтверждает личность, но сам по себе не проверяет владельца.
- Object permission не заменяет фильтр списка и правила создания.
- Сервер устанавливает owner из доверенного контекста запроса.

## Примеры кода

Запусти файл локально с Django 5.2 и DRF 3.16 (`python -m pip install "Django~=5.2.0" "djangorestframework~=3.16.0"`). Учебный Runner не включает Django и DRF. `force_authenticate` — тестовая подстановка личности, она не тестирует реальный протокол authentication.

```python
from types import SimpleNamespace
from django.conf import settings

settings.configure(REST_FRAMEWORK={"UNAUTHENTICATED_USER": None})
import django
django.setup()

from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework.views import APIView

class IsOwner(BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj["owner_id"] == request.user.pk

class NoteDetail(APIView):
    permission_classes = [IsAuthenticated, IsOwner]

    def get(self, request):
        note = {"id": 1, "owner_id": 10}
        self.check_object_permissions(request, note)
        return Response({"id": note["id"]})

factory = APIRequestFactory()
view = NoteDetail.as_view()
for user_id, expected in [(10, 200), (20, 403)]:
    request = factory.get("/notes/1/")
    force_authenticate(request, user=SimpleNamespace(pk=user_id, is_authenticated=True))
    assert view(request).status_code == expected
print("Владелец получил 200, другой пользователь получил 403")
```

## Типичные ошибки

- Защитить detail, оставив list без ограничения выборки.
- Принять владельца из тела запроса и сохранить его как доверенный.
- В своём get_object обойти вызов `check_object_permissions()`.

## Практика

Пользователю 10 принадлежат заметки 1 и 2, пользователю 20 — заметка 3. Запрос пользователя 10 на список и на `/notes/3/` использует QuerySet с фильтром по владельцу. Что увидит он в каждом ответе? Где назначить владельца при POST?

<details>
<summary>Сверка рассуждения</summary>

Список отдаст 1 и 2. Детальный поиск по отфильтрованному QuerySet не найдёт 3 и вернёт 404. Для POST назначь владельца из request.user при сохранении, а не из переданного owner_id.

</details>

## Вопросы с собеседований

1. Чем authentication отличается от permission в DRF?
2. Почему объектных permissions недостаточно для списка и создания?

## Хорошие ответы

Authenticator формирует request.user и request.auth. Permission учитывает этого пользователя в запросе и иногда на конкретном объекте. IsAuthenticated пропустит любого вошедшего, поэтому для пользовательских записей добавляю собственное ограничение владельца.

Для списка фильтрую queryset до пагинации. Для POST проверяю право создавать и устанавливаю owner из request.user в trusted коде. Для detail отдельно проверяю разрешение на найденный объект.

## Критерии хорошего ответа

- Личность и разрешение как отдельные проверки
- Разрешение на действие и объект
- Правило владения
- Фильтрация списка до выдачи
- Владелец в доверенном коде при создании

## Задача

К примеру детали добавь тест без пользователя и отдельную функцию выборки собственных записей для списка. Проверь, что изменение присланного клиентом owner_id никак не влияет на владельца новой записи.

## Шпаргалка

- Authentication определяет личность, permission определяет права.
- Object permission для детали, scoped QuerySet для списка, доверенный owner при создании.

## Источники

- [DRF: Authentication](https://www.django-rest-framework.org/api-guide/authentication/)
- [DRF: Permissions](https://www.django-rest-framework.org/api-guide/permissions/)
