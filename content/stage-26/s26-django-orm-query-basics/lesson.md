# Django ORM query basics

## Учебные цели

- Различать ленивый QuerySet, выбор одной строки и исполняемые операции изменения.
- Проверять число обновлённых строк и исключения `get()`.

## Теория

### Что это

В списке заказов нужно показать ожидающие записи, а операцию подтверждения разрешить только для ещё ожидающего заказа. Django QuerySet хранит описание выборки. Методы `filter()` и `order_by()` добавляют условия и возвращают новый QuerySet. SQL выполняется позже — например, при итерации, `list()` или `get()`.

### Как работает

| Метод | Что происходит | Что получает вызывающий код |
| --- | --- | --- |
| `filter(status="pending")` | Добавляет `WHERE` к запросу | QuerySet, в котором может быть 0, 1 или много строк |
| `get(pk=...)` | Выполняет запрос для одной записи | Объект, `DoesNotExist` или `MultipleObjectsReturned` |
| `create(...)` | Добавляет запись | Сохранённый экземпляр модели |
| `filter(...).update(...)` | Сразу выполняет SQL UPDATE | Число сопоставленных записей. `save()` модели не вызывается |
| `filter(...).delete()` | Удаляет совпадения по правилам отношений | Число удалённых объектов и счётчики по типам |

После вычисления QuerySet обычно сохраняет результат для повторной итерации по тому же объекту. Для свежего чтения построи новый QuerySet или возьми `.all()` у старого. Для смены статуса передай текущее состояние в условие `UPDATE`. Это сокращает разрыв между чтением и записью одной строки.

### Важный нюанс / ограничение

Целостность между несколькими строками или изменениями по-прежнему требует транзакции и нужных ограничений. `update()` обходит `Model.save()` и сигналы pre_save/post_save. Если на них висит нужное действие, выбери другой путь или выполни действие в явном сервисе.

## Модель понимания

Различай объект, который ещё описывает SQL, чтение результата и исполнение команды, меняющей базу. У каждой операции свой тип результата.

## Что нужно знать на Junior

- Ленивость `filter()` и точки выполнения SQL.
- Неоднозначность `get()` по неуникальному полю.
- Условие по прежнему состоянию в одном UPDATE.

## Примеры кода

Запусти файл локально в Python-окружении с Django 5.2 (`python -m pip install "Django~=5.2.0"`). Учебный Python Runner не включает Django. SQLite в памяти, таблица создаётся для этого примера через schema editor.

```python
from django.conf import settings

settings.configure(DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}})
import django
django.setup()

from django.db import connection, models

class Order(models.Model):
    status = models.CharField(max_length=20)
    class Meta:
        app_label = "demo"

with connection.schema_editor() as editor:
    editor.create_model(Order)
order = Order.objects.create(status="pending")
waiting = Order.objects.filter(status="pending")
assert list(waiting.values_list("pk", flat=True)) == [order.pk]
assert Order.objects.filter(pk=order.pk, status="pending").update(status="confirmed") == 1
assert Order.objects.filter(pk=order.pk, status="pending").update(status="confirmed") == 0
assert Order.objects.get(pk=order.pk).status == "confirmed"
assert not waiting.exists()
print("Повтор не изменил ни одной строки")
```

## Типичные ошибки

- Вызвать `get(status="pending")`, предполагая, что ожидающий заказ всегда один.
- Считать `.update()` отложенной операцией, которая выполнится при итерации.
- Повторно перебирать уже вычисленный QuerySet, ожидая всегда свежий результат.

## Практика

Есть заказы 1 и 2 со статусом `pending`. Составь выборку ожидающих, выбор заказа 2 и одну команду, которая подтверждает только 2, пока он ожидает. Предскажи состояния и возвращаемые числа при двух последовательных подтверждениях.

<details>
<summary>Сверка рассуждения</summary>

Выборка `filter(status="pending")`, одиночное чтение `get(pk=2)`, запись через `filter(pk=2, status="pending").update(status="confirmed")`. Первый раз изменится 1 строка, второй — 0. Заказ 1 остаётся pending.

</details>

## Вопросы с собеседований

1. Когда Django выполняет SQL для filter(), get() и update()?
2. Как сменить статус только у ожидающего заказа?

## Хорошие ответы

filter возвращает ленивый QuerySet. Итерация или list вычисляет набор, get выполняет выборку для одной строки и сообщает об отсутствии или неоднозначности. update отправляет UPDATE и возвращает число совпавших строк.

Строю фильтр по id и status=pending, затем update на confirmed. При первом совпадении вернётся 1. При повторе или иной исходной строке вернётся 0. Если рядом создаются связанные записи, границу транзакции определяю отдельно.

## Критерии хорошего ответа

- Ленивая выборка
- Ожидание уникального результата get
- Немедленный update
- Один условный UPDATE
- Проверка результата 0 или 1

## Задача

Добавь к примеру ещё два pending-заказа. Проверь `MultipleObjectsReturned` для `get(status="pending")`; затем удали только заказ по уникальному pk. Сверь число оставшихся строк и статус неподходящих.

## Шпаргалка

- `filter()` конструирует, `get()` читает одну строку, `update()` сразу выполняет запись.
- Проверяй число затронутых строк и учитывай кэш вычисленного QuerySet.

## Источники

- [Django 5.2: Making queries](https://docs.djangoproject.com/en/5.2/topics/db/queries/)
- [Django 5.2: QuerySet API](https://docs.djangoproject.com/en/5.2/ref/models/querysets/)
