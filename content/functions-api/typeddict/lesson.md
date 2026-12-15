# Literal and TypedDict

Форма приглашения отправляет email, роль и иногда имя. Опечатка `"raeder"` вместо `"reader"` всё ещё подходит под `dict[str, str]`. Как заранее заметить неизвестную роль и при этом разрешить запрос без имени?

## Учебные цели

- Описать ключи словаря и допустимые роли.
- Отличить отсутствующее имя от переданного `None`.
- Проверить, что именно заметит анализатор, а что произойдёт при запуске.

## Теория

### Что это

`TypedDict` задаёт статическому анализатору правила для каждого ключа. Например, email может быть произвольной строкой, а роль должна совпадать с одним из двух значений. `Literal["reader", "writer"]` перечисляет именно эти значения.

### Как работает

По умолчанию ключи `TypedDict` обязательны. Обёртка `NotRequired[str]` разрешает пропустить ключ. Когда ключ присутствует, его значение должно быть строкой. Вспомни урок 6.2. Тип `str | None` разрешает передать `None`.

### Важный нюанс / ограничение

При запуске данные остаются обычным словарём. `TypedDict` сам не отклонит неподходящие данные из JSON. Для внешнего ввода нужна отдельная проверка. Даже допустимую роль можно назначать только после проверки прав.

## Модель понимания

Возьми `{"email": "a@example.org", "role": "reader"}`. Первые два ключа на месте. Имя можно пропустить. Если добавить `"display_name": None`, ключ появится, но его значение нарушит условие `str`.

## Что нужно знать на Junior

### Обязательно

Проверяй по очереди наличие ключа и допустимость значения. Обращение `user["display_name"]` к словарю без имени вызовет `KeyError`.

## Примеры кода

Сначала предскажи, попадёт ли строка `"guest"` в словарь. Запусти `main.py` через **Run** в Python 3.12. Если открыт старый черновик, используй отдельный файл. В этом уроке сверяй результат самостоятельно, Check отключён.

```python
from typing import Literal, NotRequired, TypedDict

class UserPayload(TypedDict):
    email: str
    role: Literal["reader", "writer"]
    display_name: NotRequired[str]

user: UserPayload = {"email": "a@example.org", "role": "reader"}
print(type(user).__name__, user["role"])
print("display_name" in user)
print(user.get("display_name", "guest"))
```

```text
dict reader
False
guest
```

Первая строка показывает тип объекта и его роль. Вторая проверяет, есть ли имя. Метод `get` подставляет `"guest"` только для чтения. Добавь ещё одну проверку `"display_name" in user` после вызова, и результат останется `False`.

## Типичные ошибки

Добавив `"display_name": None`, легко ожидать ту же подстановку. Тогда `get` найдёт ключ и вернёт `None`. Такой словарь нарушает текущую аннотацию.

## Практика

Проверь две независимые замены в исходном примере. Сначала задай `"role": "admin"`. Затем верни прежнюю роль и добавь `"display_name": None`. В каждом случае предскажи замечание анализатора и фактический вывод **Run**.

<details><summary>Первая подсказка</summary>

Какие значения разрешены именно для изменённого ключа?

</details>

<details><summary>Вторая подсказка</summary>

Проверь, читает ли кто-нибудь аннотацию при создании обычного словаря.

</details>

<details><summary>Сравнить два режима</summary>

В обоих случаях mypy 1.18.2 обнаруживает несовместимое значение `TypedDict`. В первом случае Python выводит `dict admin`, `False` и `guest`. Во втором — `dict reader`, `True` и `None`. Статический анализ запускается отдельно от кнопки **Run**.

</details>

## Вопросы с собеседований

1. Чем необязательный ключ TypedDict отличается от значения None?
2. Будет ли Python проверять Literal при передаче JSON?

## Хорошие ответы

**Ответ Junior.** `NotRequired` позволяет пропустить ключ. `str | None` разрешает хранить `None`. Сочетание `NotRequired[str | None]` допускает оба варианта.

**Дополнительный вопрос.** `Literal` помогает анализатору. При чтении JSON нужна отдельная проверка, например модель Pydantic.

## Критерии хорошего ответа

Покажи словарь без поля и словарь с `None`. Объясни, какой из них пройдёт статическую проверку и почему.

## Задача

Опиши изменение бронирования. Поле `status` обязательно, допустимы только `"held"` и `"paid"`. Пропуск `note` сохраняет примечание, `None` стирает его, строка заменяет. Выведи выбранное действие для каждого из трёх запросов.

<details><summary>Подсказка</summary>

Сначала задай допустимые варианты значения `note`. Затем реши, обязателен ли сам ключ.

</details>

<details><summary>Сверить решение</summary>

```python
from typing import Literal, NotRequired, TypedDict

class Change(TypedDict):
    status: Literal["held", "paid"]
    note: NotRequired[str | None]

changes: list[Change] = [
    {"status": "held"},
    {"status": "paid", "note": None},
    {"status": "paid", "note": "late arrival"},
]
for change in changes:
    if "note" not in change:
        print("keep")
    elif change["note"] is None:
        print("clear")
    else:
        print("replace", change["note"])
```

```text
keep
clear
replace late arrival
```

Первое условие различает наличие ключа. Только после этого второй шаг проверяет значение и решает, нужно ли очистить примечание.

</details>

## Шпаргалка

### Краткий конспект

- `TypedDict` описывает поля. `Literal` ограничивает значения. `NotRequired` разрешает пропустить ключ.
- Почему роль из JSON всё равно нужно проверить до выдачи прав?

## Источники

- [Python 3.12 · TypedDict](https://docs.python.org/3.12/library/typing.html#typing.TypedDict) и [NotRequired](https://docs.python.org/3.12/library/typing.html#typing.NotRequired)
- [Python 3.12 · Literal](https://docs.python.org/3.12/library/typing.html#typing.Literal)
