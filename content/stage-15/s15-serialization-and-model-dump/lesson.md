# Serialization and `model_dump`

> [!IMPORTANT]
> **P0 · вероятность на интервью: high · 12 минут.** Pydantic v2 — validation boundary основной FastAPI trajectory.

PATCH профиля различает пропущенное поле и явное удаление имени. Проверь, какое представление передаёт эту разницу в сервис.

## Учебные цели

- Различать Python-словарь, JSON-совместимый словарь и JSON-строку.
- Выбирать ограничения выгрузки и имена полей.

## Теория

### Что это

Сериализация превращает экземпляр модели в данные для границы API, журнала или очереди. Для этого служат `model_dump` и `model_dump_json`.

### Как работает

`model_dump()` сохраняет Python-представления типа `date`, а `model_dump(mode="json")` готовит JSON-совместимые значения. `model_dump_json()` возвращает строку. `by_alias=True` использует имена сериализации, а `exclude_unset=True` исключает неустановленные поля.

### Где используется в backend

В PATCH явно переданный `None` может означать очистку поля. Выгрузка с `exclude_unset=True` оставляет его, а `exclude_none=True` удаляет. Секретные поля убираются публичной моделью или явным правилом исключения.

### Важный нюанс / ограничение

`exclude_defaults=True` сравнивает значения с умолчаниями, даже если значение явно передано. Он не заменяет `exclude_unset` в PATCH.

## Модель понимания

Сначала спроси, какие поля клиент передал, затем в каких типах и под какими именами их нужно отправить. Выбор полей и кодирование — отдельные решения.

## Что нужно знать на Junior

### Обязательно

- Python-объекты
- JSON-совместимый словарь
- JSON-строка

## Примеры кода

Сохрани пример в отдельном файле, например `demo.py`, и запусти `python demo.py` в окружении проекта с Python 3.12 и Pydantic 2.11.7.

```python
from datetime import date
from pydantic import BaseModel, Field

class ProfilePatch(BaseModel):
    display_name: str | None = Field(default=None, serialization_alias="displayName")
    changed_on: date = date(2026, 1, 1)

absent = ProfilePatch()
explicit = ProfilePatch(display_name=None)
print(absent.model_dump(exclude_unset=True))
print(explicit.model_dump(mode="json", by_alias=True, exclude_unset=True))
print(type(explicit.model_dump()["changed_on"]).__name__)
print(type(explicit.model_dump(mode="json")["changed_on"]).__name__)
```

Ожидаемый вывод:

```text
{}
{'displayName': None}
date
str
```

## Типичные ошибки

Заменить `exclude_unset=True` на `exclude_none=True` для PATCH. Тогда команда очистки имени может исчезнуть из данных для сервиса.

## Практика

**A · Предсказание.** Появится ли `displayName` при `exclude_none=True`?

**B · Найди ошибку.** Почему `model_dump(mode="json")` всё ещё даёт словарь?

**D · Самостоятельная проверка.** Добавь явно переданный `changed_on`, равный умолчанию, и сравни `exclude_unset` с `exclude_defaults`.

## Вопросы с собеседований

### Основной вопрос

Чем отличаются `model_dump()`, `model_dump(mode="json")` и `model_dump_json()`?

### Дополнительный вопрос

Что выберешь для PATCH, который должен различать отсутствие и явный null?

Сначала ответь вслух или запиши ответ, затем сравни с примером.

## Хорошие ответы

### Короткий ответ

Два режима model_dump дают словари с разными типами значений, model_dump_json даёт текст.

### Нормальный ответ уровня Junior

> Обычный словарь может содержать дату Python. JSON-режим даёт строку даты, а model_dump_json уже возвращает JSON. Для PATCH исключаю только неустановленные поля и сохраняю явный None.

### Углубление / дополнительный вопрос

Использую `exclude_unset=True`, потому что это сохраняет явно переданное None. При необходимости включаю алиасы выходных полей.

## Критерии хорошего ответа

### Что обязательно упомянуть

- Python-объекты
- JSON-совместимый словарь
- JSON-строка

### Частые неправильные ответы

- «JSON-режим model_dump возвращает строку».
- «exclude_none сохраняет команду очистки поля».

## Задача

Обработай входы `{}`, `{"display_name": "Aida"}`, `{"display_name": None}`. При выгрузке с `exclude_unset=True` и `by_alias=True` первый не даёт поля имени, второй даёт новое имя, третий оставляет явное `None`. Проверь все три результата.

<details><summary>Первая подсказка</summary>

Отметь, был ли ключ передан, прежде чем смотреть его значение.

</details>

<details><summary>Сверить ход рассуждения</summary>

Выбирай `exclude_unset` для сохранения различия между отсутствием и явным None. Обращение к alias — отдельная настройка выгрузки.

</details>

## Шпаргалка

- `model_dump` возвращает словарь.
- Режим JSON меняет представление значений.
- `model_dump_json` возвращает JSON-строку.
- Самопроверка. Какие флаги сохраняют явное None при частичном обновлении?

## Источники

- [Concepts · serialization](https://docs.pydantic.dev/2.11/concepts/serialization/)
- [Concepts · fields](https://docs.pydantic.dev/2.11/concepts/fields/)

Документация сверена с поведением Pydantic 2.11.7 в окружении проекта. Дата проверки: **2026-12-09**.
