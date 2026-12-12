# APIView, generic views and ViewSet

Клиент запросил `/books/999/`. Маршрут подходит, но такой книги нет. Как отличить этот случай от опечатки в URL или попытки удалить книгу через API только для чтения?

## Учебные цели

- Подобрать APIView, generic view или ViewSet по поведению конечной точки.
- Объяснить, как маршрутизатор связывает HTTP-метод, маршрут и действие ViewSet.

## Теория

### Что это

В 26.1 `URLconf` выбирал функцию. В DRF можно выбрать класс, у которого есть несколько обработчиков. Для списка и карточки пригодится общий набор действий (`ViewSet`). Маршрутизатор (`router`) связывает действия с URL и методами HTTP. Команду импорта удобно описать отдельно через `APIView`.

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

Запусти `python example.py` в локальном окружении 26.7 (Django 5.2.20, DRF 3.16.1). Встроенный Runner не содержит этих библиотек. Тестовый клиент `APIClient` пройдёт через URLconf без сетевого сервера. Вместо базы — каталог с одной книгой.

```python
from django.conf import settings

settings.configure(ROOT_URLCONF=__name__, ALLOWED_HOSTS=["testserver"], REST_FRAMEWORK={"UNAUTHENTICATED_USER": None})
import django
django.setup()

from rest_framework import routers, viewsets
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.test import APIClient

books = {1: {"id": 1, "title": "Каталог"}}

class BookViewSet(viewsets.ViewSet):
    lookup_value_converter = "int"

    def list(self, request):
        return Response(list(books.values()))

    def retrieve(self, request, pk=None):
        if pk not in books:
            raise NotFound()
        return Response(books[pk])

router = routers.SimpleRouter(use_regex_path=False)
router.register("books", BookViewSet, basename="book")
urlpatterns = router.urls
client = APIClient()
listing = client.get("/books/")
detail = client.get("/books/1/")
assert listing.json() == [books[1]] and detail.json() == books[1]
codes = [listing.status_code, detail.status_code,
         client.get("/books/abc/").status_code,
         client.get("/books/999/").status_code,
         client.post("/books/", {"title": "новая"}, format="json").status_code]
print(codes)
assert codes == [200, 200, 404, 404, 405]
```

Ожидается `[200, 200, 404, 404, 405]`. Сначала срабатывают `list` и `retrieve`. Два следующих ответа выглядят одинаково, но причины разные.

- `use_regex_path=False` включает преобразователи путей Django. Правило `int` отклоняет `abc` ещё до вызова `retrieve`.
- Число 999 проходит в `retrieve`. В словаре нет такого ключа, поэтому обработчик поднимает `NotFound`.
- Адрес списка существует. Для POST у него нет действия `create`, поэтому ответ — 405.

## Типичные ошибки

- Взять ModelViewSet по умолчанию и неожиданно открыть операции изменения.
- Создать метод `get()` в ViewSet и ожидать, что router распознает `list`.
- Реализовать целый список на APIView вручную при стандартных требованиях к фильтру и пагинации.

## Практика

Есть каталог с разрешёнными GET списка и GET карточки. Импорт запускается только отдельной POST-командой. Разложи требования по базовым классам. Назови способ проверить отсутствие DELETE.

<details>
<summary>Подсказка</summary>

Раздели требования на действия над книгами и команду запуска. Для проверки метода используй адрес существующей книги.

</details>

<details>
<summary>Сверка рассуждения</summary>

Для двух связанных чтений модели подойдёт `ReadOnlyModelViewSet` с маршрутизатором. Для команды — отдельный `APIView` с методом `post`. В примере проверь, что `client.delete("/books/1/")` вернёт 405.

</details>

## Вопросы с собеседований

1. Что выбрать для read-only каталога и отдельной команды запуска импорта?
2. Чем list в ViewSet отличается от get в APIView?

## Хорошие ответы

**Ответ Junior.** Для чтения каталога возьму ViewSet с `list` и `retrieve`. Если настройки сильно различаются, разделю обработчики. Для запуска импорта подойдёт отдельный `APIView`.

**Follow-up.** В `APIView` для GET вызывается метод `get`. У `ViewSet` маршрутизатор связывает GET коллекции с `list`, а GET карточки с `retrieve`.

## Критерии хорошего ответа

- Различие операций ресурса и команды
- Явный read-only набор
- Router связывает actions с методами
- Действие и HTTP-глагол
- Разные маршруты list и retrieve

## Задача

Добавь в демо отдельный `APIView` для POST `/book-import/`. Пусть учебная команда возвращает 202 без реального импорта. Проверь, что GET этого пути и POST к `/books/` дают 405. В 26.9 установим ещё одно условие — кому доступна операция.

## Шпаргалка

- APIView — ручной HTTP-метод, generic view — стандартная операция.
- ViewSet — набор действий; router выбирает маршруты и методы, объявленные этими действиями.

## Источники

- [DRF: Views](https://www.django-rest-framework.org/api-guide/views/)
- [DRF: Generic views](https://www.django-rest-framework.org/api-guide/generic-views/)
- [DRF: ViewSets](https://www.django-rest-framework.org/api-guide/viewsets/)
- [DRF: преобразователи пути в SimpleRouter](https://www.django-rest-framework.org/api-guide/routers/#using-django-path-with-routers)
