# Authentication and permissions

Покупатель вошёл в приложение и открыл ссылку на чужую заметку. Адрес существует, метод GET разрешён. Как убедиться, что заметка принадлежит именно этому человеку?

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

- `IsAuthenticated` проверяет, что пользователь уже опознан. Определением личности занимается отдельный механизм аутентификации.
- Object permission не заменяет фильтр списка и правила создания.
- Сервер устанавливает owner из доверенного контекста запроса.

## Примеры кода

Запусти `python example.py` в локальном окружении 26.7 (Django 5.2.20, DRF 3.16.1). Встроенный Runner не содержит этих библиотек. В отличие от клиента из 26.8, `APIRequestFactory` только создаёт запрос. Мы сами вызываем обработчик, минуя поиск URL. `force_authenticate` подставляет учебную личность для проверки прав. Реальный вход здесь не проверяем.

```python
from types import SimpleNamespace
from django.conf import settings

settings.configure(REST_FRAMEWORK={"UNAUTHENTICATED_USER": None})
import django
django.setup()

from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate
from rest_framework.views import APIView

class IsOwner(BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj["owner_id"] == request.user.pk

class NoteDetail(APIView):
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsAuthenticated, IsOwner]

    def get(self, request):
        note = {"id": 1, "owner_id": 10}
        self.check_object_permissions(request, note)
        return Response({"id": note["id"]})

factory = APIRequestFactory()
view = NoteDetail.as_view()
for user_id, expected in [(10, 200), (20, 403), (None, 403)]:
    request = factory.get("/notes/1/")
    if user_id is not None:
        force_authenticate(request, user=SimpleNamespace(pk=user_id, is_authenticated=True))
    response = view(request)
    print(user_id, response.status_code)
    assert response.status_code == expected
    assert ("id" in response.data) == (user_id == 10)
```

| Вывод | Где принято решение |
| --- | --- |
| `10 200` | Пользователь опознан, `check_object_permissions` находит совпадение с `owner_id` |
| `20 403` | Пользователь опознан, но `IsOwner` запрещает чтение |
| `None 403` | `IsAuthenticated` останавливает запрос ещё до `get`. Здесь используется `SessionAuthentication`, который не предлагает клиенту схему входа через `WWW-Authenticate` |

## Типичные ошибки

- Защитить detail, оставив list без ограничения выборки.
- Принять владельца из тела запроса и сохранить его как доверенный.
- В своём get_object обойти вызов `check_object_permissions()`.

## Практика

Пользователю 10 принадлежат заметки 1 и 2, пользователю 20 — заметка 3. Запрос пользователя 10 на список и на `/notes/3/` использует QuerySet с фильтром по владельцу. Что увидит он в каждом ответе? Где назначить владельца при POST?

<details>
<summary>Подсказка</summary>

В примере заметка найдена до проверки владельца. В упражнении сначала исключи чужие записи. Есть ли теперь заметка 3 среди доступных объектов?

</details>

<details>
<summary>Сверка рассуждения</summary>

Список отдаст 1 и 2. Детальный поиск по отфильтрованному QuerySet не найдёт 3 и вернёт 404. Для POST назначь владельца из request.user при сохранении, а не из переданного owner_id.

</details>

## Вопросы с собеседований

1. Чем authentication отличается от permission в DRF?
2. Почему объектных permissions недостаточно для списка и создания?

## Хорошие ответы

**Ответ Junior.** Аутентификация определяет пользователя. Разрешение проверяет, можно ли ему выполнить действие. Для личной заметки проверяю и владельца объекта.

**Follow-up.** У списка проверка отдельной записи не вызывается автоматически. Фильтрую выборку до пагинации. При создании объекта ещё нет, поэтому проверяю право создавать и беру владельца из `request.user`.

## Критерии хорошего ответа

- Личность и разрешение как отдельные проверки
- Разрешение на действие и объект
- Правило владения
- Фильтрация списка до выдачи
- Владелец в доверенном коде при создании

## Задача

Напиши две функции для списка словарей. Первая выбирает заметки пользователя. Вторая создаёт запись из разрешённого поля `title` и номера текущего пользователя. Проверь, что если пользователь 10 прислал `owner_id=20`, запись всё равно принадлежит 10 и видна только в его списке. В 26.10 разделим этот список на страницы.

## Шпаргалка

- Authentication определяет личность, permission определяет права.
- Object permission для детали, scoped QuerySet для списка, доверенный owner при создании.

## Источники

- [DRF: Authentication](https://www.django-rest-framework.org/api-guide/authentication/)
- [DRF: Permissions](https://www.django-rest-framework.org/api-guide/permissions/)
