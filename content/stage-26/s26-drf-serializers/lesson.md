# DRF serializers

Клиент прислал для новой заметки номер 999 и приоритет `"2"` строкой. Что из этого стоит доверить клиенту, что преобразовать и что оставить серверу?

## Учебные цели

- Проследить цепочку от входного словаря до `validated_data`, `save()` и выходного представления.
- Выбрать между Serializer и ModelSerializer и не открыть служебное поле на запись.

## Теория

### Что это

В 26.5 мы читали объекты и собирали данные для ответа. Django REST Framework (DRF) помогает описать обе стороны обмена. Сериализатор (`Serializer`) проверяет входные поля и превращает их в Python-значения. На выходе он выбирает поля, которые клиенту разрешено видеть. Админка Django для этого не нужна.

### Как работает

1. Передай `data=request.data`. `is_valid(raise_exception=True)` выполняет проверки типов, валидаторы полей и общую `validate()`. После успеха доступен `validated_data`.
2. `save()` вызывает `create(validated_data)`, когда у сериализатора нет instance, или `update(instance, validated_data)`, когда есть. При `partial=True` пропущенные обязательные поля допустимы, но те, что переданы, всё ещё проверяются.
3. `serializer.data` строит внешнее представление, может включать read-only fields и исключает write-only fields. Для записи после успешной проверки сначала вызови `save()`, затем читай выходное представление.
4. `ModelSerializer` строит часть полей, валидаторов и стандартный create/update по модели. Явно перечисляй поля и доступ на запись. Вложенный read часто прост. Вложенная запись требует описать создание и изменение связанных объектов, пустые значения и транзакцию.

### Важный нюанс / ограничение

Валидатор входа не заменяет разрешения и ограничения БД. Проверка уникальности до записи может успеть пройти в двух запросах, если самой уникальности не гарантирует база. Для сохранения служебного владельца используй доверенное значение из аутентифицированного запроса.

## Модель понимания

Сериализатор держит границу между внешними данными и их внутренним представлением. Сначала проверяем форму, затем по разрешённому сценарию изменяем состояние, после этого формируем ответ.

## Что нужно знать на Junior

- Когда использовать `instance` и `data`.
- Где найти ошибки и проверенные значения.
- Как работают `read_only`, `write_only` и `partial`.

## Примеры кода

В отдельном окружении Python 3.12 из 26.1 выполни `python -m pip install Django==5.2.20 djangorestframework==3.16.1`. Сохрани блок в `example.py` и запусти `python example.py`. Так же запускаются следующие примеры DRF. Встроенный Runner эти библиотеки не содержит.

Для наглядности `create` и `update` вернут словари, без записи в БД. `id` доступен только для чтения (`read_only`). Предскажи ID и тип приоритета после создания.

```python
from django.conf import settings

settings.configure(USE_I18N=False)
import django
django.setup()

from rest_framework import serializers

class NoteSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    title = serializers.CharField(max_length=50)
    priority = serializers.IntegerField(min_value=1, max_value=3)

    def create(self, validated_data):
        return {"id": 1, **validated_data}

    def update(self, instance, validated_data):
        return {**instance, **validated_data}

draft = NoteSerializer(data={"id": 999, "title": "Проверить миграцию", "priority": "2"})
draft.is_valid(raise_exception=True)
assert draft.validated_data["priority"] == 2
assert "id" not in draft.validated_data
note = draft.save()
assert draft.data["id"] == 1
patch = NoteSerializer(note, data={"priority": 3}, partial=True)
patch.is_valid(raise_exception=True)
assert patch.save() == {**note, "priority": 3}
invalid = NoteSerializer(note, data={"priority": 0}, partial=True)
assert not invalid.is_valid() and "priority" in invalid.errors
print(dict(patch.data))
```

На экране `{'id': 1, 'title': 'Проверить миграцию', 'priority': 3}`. На входе `is_valid` пропустил только заголовок и приоритет, превратив `"2"` в число. Метод `create` сам выбрал ID 1. При частичном обновлении `partial=True` позволил не отправлять заголовок заново, поэтому `update` изменил только приоритет. Ноль проверку не прошёл. До `save` в этой ветке дело не дошло.

## Типичные ошибки

- Подставить `request.data` напрямую в сохранение, обходя `validated_data`.
- Перенести весь набор полей модели в открытый `ModelSerializer` без проверки разрешённых полей.
- Читать `.data` до `save()` на пути записи. DRF не разрешит затем вызвать `save()` у этого экземпляра.

## Практика

В примере переданы `{"id": 99, "title": "Отчёт", "priority": "3"}`. Какие значения окажутся в `validated_data` и какой id вернётся? Что произойдёт при PATCH с приоритетом 4 без title?

<details>
<summary>Подсказка</summary>

Проследи отдельно, что попало в `validated_data` и что добавил `create`. Какое ограничение на число продолжает действовать и при частичном обновлении?

</details>

<details>
<summary>Сверка рассуждения</summary>

Проверенные поля — title и priority как число 3. id задаёт create и вернётся 1. Пропуск title разрешён при partial=True, но priority=4 не пройдёт ограничение.

</details>

## Вопросы с собеседований

1. Что происходит от Serializer(data=...) до save() и .data?
2. Что настроить, если ModelSerializer содержит вложенные записи?

## Хорошие ответы

**Ответ Junior.** Вызываю `is_valid`, читаю проверенные значения или ошибки. `save` выбирает `create` без исходного объекта и `update` с ним. После сохранения `.data` строит ответ по объявленным полям.

**Follow-up.** Для записи вложенного объекта явно определю в `create` и `update`, что делать при пропуске или пустом значении. Если изменения должны сохраниться вместе, объединю их в транзакцию.

## Критерии хорошего ответа

- Последовательность is_valid, save, data
- create/update зависят от instance
- Входные поля и выходное представление
- Явные create или update для вложенной записи
- Поведение при пропуске, пустом вводе и ошибке
- Транзакционная граница

## Задача

Добавь строковое поле `summary` с `max_length=80` и `write_only=True`. Передай его и при создании. Проверь, что оно есть в `validated_data` и в возвращённом словаре `note`, но отсутствует в `draft.data`. Сравни строки длиной 80 и 81. Где появится ошибка?

## Шпаргалка

- `is_valid()` валидирует, `save()` делегирует create или update, `.data` строит ответ.
- Служебные поля имеют явно заданный доступ, а для вложенной записи нужен явный контракт.

Теперь осталось выбрать, какой обработчик примет HTTP-запрос. В 26.8 разберём это на адресах каталога.

## Источники

- [DRF: Serializers](https://www.django-rest-framework.org/api-guide/serializers/)
- [DRF: Serializer fields](https://www.django-rest-framework.org/api-guide/fields/)
