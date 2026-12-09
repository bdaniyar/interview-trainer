# APIView, generic views and ViewSet

## Учебные цели

- Подобрать APIView, generic view или ViewSet по поведению конечной точки.
- Объяснить, как маршрутизатор связывает HTTP-метод, маршрут и действие ViewSet.

## Теория

### Что это

У каталога есть список и карточка товара, а у импорта — отдельная команда запуска. Все три варианта DRF работают поверх HTTP и общего конвейера проверки запроса, но различаются тем, сколько поведения приложение описывает самостоятельно.

### Как работает

| Подход | Где писать поведение | Пример применения |
| --- | --- | --- |
| `APIView` | Явные методы `get`, `post` | Кнопка запуска импорта с особым контрактом |
| `ListAPIView`, `RetrieveAPIView` и другие generic views | QuerySet, сериализатор, настройки и хуки стандартной операции | Отдельная ручка для списка или карточки |
| `ViewSet` или `ModelViewSet` | Действия `list`, `retrieve`, `create`; router связывает их с URL и HTTP | Семейство ручек одного ресурса |

`ModelViewSet` включает операции чтения и записи. Для каталога только на чтение используй `ReadOnlyModelViewSet` или собирай набор из нужных mixins. При ручной привязке `ViewSet.as_view({"get": "list"})` карта действий видна явно. Router создаёт её по стандартным именам действий и позволяет подключать дополнительные `@action`.

### Важный нюанс / ограничение

Роутер не выбирает разрешения и не решает, кому видна запись. Публичную поверхность проверяй тестом фактических маршрутов и методов, особенно после добавления mixins или служебного `@action`.

## Модель понимания

Начни с операций, которые реально обещает API. Выбери базовый класс, который реализует такую операцию или группу операций с наименьшим количеством ручного кода.

## Что нужно знать на Junior

- APIView диспетчеризует по HTTP-методам.
- Generic views предоставляют стандартные операции над коллекцией и объектом.
- У ViewSet имена actions связываются с HTTP через router или явную карту.

## Примеры кода

Запусти файл локально с Django 5.2 и DRF 3.16 (`python -m pip install "Django~=5.2.0" "djangorestframework~=3.16.0"`). Учебный Runner не включает Django и DRF. Тестовый клиент вызывает маршруты, созданные router. Аутентификацию в примере отключили, чтобы сосредоточиться на карте действий.

```python
from django.conf import settings

settings.configure(ROOT_URLCONF=__name__, ALLOWED_HOSTS=["testserver"], REST_FRAMEWORK={"UNAUTHENTICATED_USER": None})
import django
django.setup()

from rest_framework import routers, viewsets
from rest_framework.response import Response
from rest_framework.test import APIClient

class BookViewSet(viewsets.ViewSet):
    def list(self, request):
        return Response([{"id": 1, "title": "Каталог"}])

    def retrieve(self, request, pk=None):
        return Response({"id": int(pk)})

router = routers.SimpleRouter()
router.register("books", BookViewSet, basename="book")
urlpatterns = router.urls
client = APIClient()
assert client.get("/books/").json() == [{"id": 1, "title": "Каталог"}]
assert client.get("/books/1/").json() == {"id": 1}
assert client.post("/books/", {"title": "новая"}, format="json").status_code == 405
print("Список и карточка доступны, создание не объявлено")
```

## Типичные ошибки

- Взять ModelViewSet по умолчанию и неожиданно открыть операции изменения.
- Создать метод `get()` в ViewSet и ожидать, что router распознает `list`.
- Реализовать целый список на APIView вручную при стандартных требованиях к фильтру и пагинации.

## Практика

Есть каталог с разрешёнными GET списка и GET карточки. Импорт запускается только отдельной POST-командой. Разложи требования по базовым классам. Назови способ проверить отсутствие DELETE.

<details>
<summary>Сверка рассуждения</summary>

Для двух связанных чтений подойдёт ReadOnlyModelViewSet с router, для команды — отдельная APIView с post. Можно написать две generic views. Проверь actual response 405 на DELETE для существующего detail URL.

</details>

## Вопросы с собеседований

1. Что выбрать для read-only каталога и отдельной команды запуска импорта?
2. Чем list в ViewSet отличается от get в APIView?

## Хорошие ответы

Каталог имеет стандартные list и retrieve. Использую read-only ViewSet с router или две generic views, если их настройки сильно различаются. Импорт — явный POST с собственной семантикой, для него подходит APIView.

APIView вызывает метод с именем HTTP-глагола. У ViewSet router или as_view связывает GET коллекции с list, а GET карточки с retrieve. Один ViewSet обслуживает оба пути.

## Критерии хорошего ответа

- Различие операций ресурса и команды
- Явный read-only набор
- Router связывает actions с методами
- Действие и HTTP-глагол
- Разные маршруты list и retrieve

## Задача

Добавь в демо отдельный `APIView` для POST `/book-import/` и проверь, что GET этого пути даёт 405. Убедись, что доступность команды не добавила POST к `/books/`.

## Шпаргалка

- APIView — ручной HTTP-метод, generic view — стандартная операция.
- ViewSet — набор действий; router выбирает маршруты и методы, объявленные этими действиями.

## Источники

- [DRF: Views](https://www.django-rest-framework.org/api-guide/views/)
- [DRF: Generic views](https://www.django-rest-framework.org/api-guide/generic-views/)
- [DRF: ViewSets](https://www.django-rest-framework.org/api-guide/viewsets/)
