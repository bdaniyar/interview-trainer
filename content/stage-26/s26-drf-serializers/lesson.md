# DRF serializers

## Учебные цели

- Проследить цепочку от входного словаря до `validated_data`, `save()` и выходного представления.
- Выбрать между Serializer и ModelSerializer и не открыть служебное поле на запись.

## Теория

### Что это

Для создания заметки API принимает заголовок и уровень важности, но не позволяет клиенту присваивать внутренний ID. DRF Serializer описывает поля представления и преобразование входа в Python-значения. При ошибке поля можно вернуть клиенту понятный 400.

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

Запусти файл локально с Django 5.2 и DRF 3.16 (`python -m pip install "Django~=5.2.0" "djangorestframework~=3.16.0"`). Учебный Runner не включает Django и DRF. Демонстрация без БД показывает открытое представление и действие read-only поля.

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
print(patch.data)
```

## Типичные ошибки

- Подставить `request.data` напрямую в сохранение, обходя `validated_data`.
- Перенести весь набор полей модели в открытый `ModelSerializer` без проверки разрешённых полей.
- Читать `.data` до `save()` на пути записи. DRF не разрешит затем вызвать `save()` у этого экземпляра.

## Практика

В примере переданы `{"id": 99, "title": "Отчёт", "priority": "3"}`. Какие значения окажутся в `validated_data` и какой id вернётся? Что произойдёт при PATCH с приоритетом 4 без title?

<details>
<summary>Сверка рассуждения</summary>

Проверенные поля — title и priority как число 3. id задаёт create и вернётся 1. Пропуск title разрешён при partial=True, но priority=4 не пройдёт ограничение.

</details>

## Вопросы с собеседований

1. Что происходит от Serializer(data=...) до save() и .data?
2. Что настроить, если ModelSerializer содержит вложенные записи?

## Хорошие ответы

Вызываю is_valid, читаю проверенные значения или ошибки. save выбирает create без instance и update с instance. После записи .data строит ответ по объявленным полям. Для частичного обновления передаю partial=True.

Чтение вложенного объекта и запись имеют разные обязанности. Для записи определяю поведение при пропуске, пустом значении и нескольких связанных объектах. Проверяю права и сохраняю связанные изменения в одной транзакции, если это нужно по контракту.

## Критерии хорошего ответа

- Последовательность is_valid, save, data
- create/update зависят от instance
- Входные поля и выходное представление
- Явные create или update для вложенной записи
- Поведение при пропуске, пустом вводе и ошибке
- Транзакционная граница

## Задача

Добавь поле `summary` с max_length=80 и `write_only=True`. Протестируй, что оно попадает в `validated_data`, влияет на сохранение и отсутствует в выходном `.data`. Проверь отдельно слишком длинное значение.

## Шпаргалка

- `is_valid()` валидирует, `save()` делегирует create или update, `.data` строит ответ.
- Служебные поля имеют явно заданный доступ, а для вложенной записи нужен явный контракт.

## Источники

- [DRF: Serializers](https://www.django-rest-framework.org/api-guide/serializers/)
- [DRF: Serializer fields](https://www.django-rest-framework.org/api-guide/fields/)
