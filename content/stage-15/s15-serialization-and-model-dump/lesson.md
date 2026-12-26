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

Попробуй предсказать четыре строки. В какой выгрузке появится ключ `displayName` и какого типа будет дата до и после преобразования?

Нажми **Открыть пример** и **Run**. Код выполняется отдельно от `main.py` задания. В Runner доступны Python 3.12 и Pydantic 2.11.7.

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

<details>
<summary>Сверить вывод и ход выполнения</summary>

```text
{}
{'displayName': None}
date
str
```

Для PATCH важно различать отсутствие поля и явное значение по умолчанию.

Обе модели хранят `display_name=None`. Во второй модели поле было передано при создании. Это видно в `explicit.model_fields_set`. Поэтому при исключении неустановленных полей ключ остаётся только во второй выгрузке. Дата в режиме JSON превращается в строку, контейнер остаётся словарём.

</details>

## Типичные ошибки

Заменить `exclude_unset=True` на `exclude_none=True` для PATCH. Тогда команда очистки имени может исчезнуть из данных для сервиса.

## Практика

Попробуй `ProfilePatch(changed_on=date(2026, 1, 1))`. Сравни `model_dump(exclude_unset=True)` и `model_dump(exclude_defaults=True)`. Затем выясни, что произойдёт при `explicit.model_dump(exclude_unset=True, exclude_none=True)`.

<details>
<summary>Первая подсказка</summary>

Посмотри отдельно на `model_fields_set` и на совпадение значений с умолчаниями.

</details>

<details>
<summary>Подсказка по шагам</summary>

Для каждого флага задай отдельный вопрос. Пришёл ли ключ? Совпало ли значение с умолчанием? Равно ли оно `None`?

</details>

<details>
<summary>Сверить три выгрузки</summary>

При `exclude_unset` явно переданная дата сохранится как `datetime.date(2026, 1, 1)` под ключом `changed_on`. При `exclude_defaults` словарь пуст. Последний вызов с `exclude_none` тоже даст `{}`, поэтому команда очистки потеряется.

</details>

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

Сервис принимает частичное изменение брони и отправляет публичное событие. Реализуй `public_patch(data)` для словаря с внутренними именами. Используй Pydantic v2 и модель `BookingPatch` из заготовки. Не меняй входной словарь.

| Поле Python | Тип и умолчание | Ключ события |
| --- | --- | --- |
| `guest_name` | `str` или `None`, по умолчанию `None` | `guestName` |
| `arrival_on` | `date` или `None`, по умолчанию `None` | `arrivalOn` |
| `notify` | `bool`, по умолчанию `False` | `notify` |

Верни JSON-совместимый **словарь** только с переданными полями таблицы. Сохрани явные `None` и `False`. Дата должна стать строкой `YYYY-MM-DD`. Поле `internal_note` и любые дополнительные ключи не выпускай наружу, даже если модель сохраняет их. Ошибочная дата должна вызвать `pydantic.ValidationError`.

Например, `{}` даёт `{}`, а `{"guest_name": None, "notify": False, "internal_note": "test"}` даёт `{"guestName": None, "notify": False}`. Если осталась старая заметка без модели, создай `BookingPatch(BaseModel)` по таблице с `ConfigDict(extra="allow")` и полем `internal_note: str | None = None`. Для имён события используй `Field(serialization_alias=...)`.

В новой заготовке `main.py` запусти пример задания через **Run**. Если осталась прежняя заметка, сохрани её и допиши функцию из условия в том же файле. Кнопка **Проверить** (Check) запускает отдельные тесты.

<details>
<summary>Первая подсказка</summary>

Сначала получи валидную модель. Отдельно определи разрешённые поля, затем настрой их имена и формат значений для очереди.

</details>

<details>
<summary>Как проверить себя</summary>

Сравни отсутствие имени с его явной очисткой. Добавь незнакомый служебный ключ и проверь, что его нет в событии. Фильтр `include` принимает имена Python до применения алиасов.

</details>

## Шпаргалка

- `model_dump` возвращает словарь.
- Режим JSON меняет представление значений.
- `model_dump_json` возвращает JSON-строку.
- Самопроверка. Какие флаги сохраняют явное None при частичном обновлении?

## Источники

- [Concepts · serialization](https://docs.pydantic.dev/2.11/concepts/serialization/)
- [Concepts · fields](https://docs.pydantic.dev/2.11/concepts/fields/)

Документация сверена с поведением Pydantic 2.11.7 в окружении проекта. Дата проверки — **2026-12-26**.
