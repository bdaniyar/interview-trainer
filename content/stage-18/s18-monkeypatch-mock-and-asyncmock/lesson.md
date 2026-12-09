# `monkeypatch`, Mock and AsyncMock

## Учебные цели

Подмени значение окружения или зависимость в точке обращения и проверь, была ли асинхронная операция действительно ожидаема через await.

## Теория

### Что это

Фикстура pytest `monkeypatch` временно меняет окружение и атрибуты. `Mock` задаёт реакцию и записывает обычные вызовы. `AsyncMock` моделирует зависимость, которую вызывающий код должен ожидать через `await`.

### Как работает

После `from payments import charge` у модуля `checkout` появляется своё имя `charge`. Вызов `charge()` внутри `checkout` читает это локальное имя. Подмена `payments.charge` после импорта уже не изменит `checkout.charge`. Если код вместо этого выполняет `payments.charge()`, подменяй атрибут объекта `payments`, к которому обращается код.

Для переменной окружения используй `monkeypatch.setenv`. Читай переменную после подмены: строка, уже присвоенная глобальной константе при импорте, сама не обновится.

### Важный нюанс / ограничение

У `AsyncMock` вызов и ожидание — разные события. `assert_called_once_with` может пройти, если забыли `await`. Для асинхронной границы проверь `assert_awaited_once_with`.

## Модель понимания

Разбери выражение, которое ищет зависимость. Подставь тестовый объект именно в это место. Затем проверь результат и тот вид взаимодействия, который обещает контракт.

## Что нужно знать на Junior

### Обязательно

- Временно изменённое окружение monkeypatch восстанавливает после теста.
- Подменяй имя в пространстве, откуда его читает проверяемый код.
- Выбирай проверку await для coroutine-интерфейса.

## Примеры кода

Управляемый шлюз должен получить один заказ и вернуть его новый статус.

```python
import asyncio
from unittest.mock import AsyncMock


async def status(fetch_order, order_id: int) -> str:
    order = await fetch_order(order_id)
    return order["status"]


fetch = AsyncMock(return_value={"status": "paid"})
assert asyncio.run(status(fetch, 42)) == "paid"
fetch.assert_awaited_once_with(42)
```

## Типичные ошибки

- Менять функцию в модуле происхождения после того, как другой модуль привязал собственное имя.
- Заменять асинхронную функцию обычным Mock и пытаться ожидать его строковый результат.

## Практика

Тест подменяет `payments.charge`, но `checkout` уже сделал `from payments import charge`. Куда перенести подмену? Что изменить, если вызов внутри `checkout` асинхронный?

<details>
<summary>Подсказка 1</summary>

Прочитай выражение вызова в checkout после from-импорта.

</details>

<details>
<summary>Подсказка 2</summary>

У обычного вызова и у await разные события. Проверяй событие, от которого зависит контракт.

</details>

<details>
<summary>Сверить ход решения</summary>

Поменяй `checkout.charge`. Для асинхронного вызова используй `AsyncMock` и проверь ожидание через `assert_awaited_once_with`.

</details>

## Вопросы с собеседований

1. Где заменить charge после from-импорта в checkout?
2. Как убедиться, что асинхронная зависимость не только вызвана?

## Хорошие ответы

<details>
<summary>Сверить ответы</summary>

1. Подменить checkout.charge, так как вызов разрешает имя в пространстве checkout. При обращении через объект модуля нужно менять атрибут этого объекта.
2. Проверить `assert_awaited_once_with` у AsyncMock. Обычная проверка вызова может пройти даже при забытом await.

</details>

## Критерии хорошего ответа

<details>
<summary>Открыть критерии</summary>

- Подменить checkout.charge, так как вызов разрешает имя в пространстве checkout. Не допускай ошибку: Подменить `payments.charge` после копирования ссылки в checkout.
- Проверить `assert_awaited_once_with` у AsyncMock. Не допускай ошибку: Проверить только `assert_called_once_with` для операции, которая должна быть ожидаема.

</details>

## Задача

Для функции, читающей `APP_REGION` при вызове, напиши тест с `monkeypatch.setenv("APP_REGION", "east")` и одним явным ожидаемым значением.

## Шпаргалка

Импорт может создать отдельную привязку имени. monkeypatch восстанавливает временные изменения. У AsyncMock проверяй await.

Дальше — «FastAPI tests». Тот же принцип применяется к подмене зависимости FastAPI.

## Источники

- [pytest, monkeypatch](https://docs.pytest.org/en/stable/how-to/monkeypatch.html)
- [Python, где выполнять подмену и AsyncMock](https://docs.python.org/3/library/unittest.mock.html#where-to-patch)
