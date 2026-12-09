# `functools.wraps`

> [!IMPORTANT]
> **P0 · вероятность на интервью: high · 12 минут.** Python указан в 18/18; functions/scope/decorators регулярно проверяют на screening.

После добавления трассировки обработчик отображается в документации как `wrapper(*args, **kwargs)`. Обёртка вызывает нужную функцию, но инструменты видят её собственные имя и сигнатуру.

## Учебные цели

- Объяснить, какие метаданные переносит `functools.wraps`.
- Найти оригинал через `__wrapped__` и сравнить `inspect.signature`.
- Сохранить вызов и результат независимо от переноса метаданных.

## Теория

### Что это

`functools.wraps(original)` настраивает функцию-обёртку. Он переносит стандартные метаданные исходной функции, включая имя, документацию и аннотации, и устанавливает `__wrapped__`.

### Как работает

Инструмент может прочитать `__wrapped__` и добраться до оригинала. Например, `inspect.signature` по умолчанию следует по этой ссылке. Если вызвать `inspect.signature` с `follow_wrapped=False`, увидишь параметры самой обёртки.

### Важный нюанс / ограничение

`wraps` сам не пересылает аргументы, не возвращает результат вызова и не превращает синхронную функцию в корутину. Эти свойства определяются кодом обёртки.

## Модель понимания

Проверь двумя тестами: первый спрашивает, какие сведения видят инструменты, второй вызывает функцию и сравнивает наблюдаемый результат.

## Что нужно знать на Junior

### Обязательно

- preserving `__name__`
- docstring
- annotations
- `__wrapped__`

### Полезно

- why frameworks/tools care

### Можно не учить глубоко

- implementation internals, не влияющие на Junior-код и типичный interview дополнительный вопрос

## Примеры кода

### `functools.wraps`: отдельный пример

```python
from functools import wraps

def traced(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        return function(*args, **kwargs)
    return wrapper

@traced
def health() -> dict[str, str]:
    return {"status": "ok"}

print(health.__name__, health.__annotations__)
```

`wraps` сохраняет metadata и `__wrapped__`, нужные introspection и framework-коду.

## Типичные ошибки

wraps автоматически вызывает оригинал и пересылает аргументы. Проверь это утверждение на коде из урока и объясни, где механизм даёт другой результат.

## Практика

У функции `def render(value: int) -> str` появилась обёртка `def wrapper(*args, **kwargs)` с `wraps(render)`. Какие сигнатуры покажет `inspect.signature` в двух режимах?

<details>
<summary>Подсказка</summary>

Один режим следует по `__wrapped__`, другой рассматривает сам wrapper.

</details>

<details>
<summary>Сверить результат</summary>

По умолчанию видна сигнатура `(value: int) -> str`. При `follow_wrapped=False` видны `*args, **kwargs`; аннотации исходной функции всё равно скопированы.

</details>

## Предсказание результата кода

### Decorator меняет вызываемый объект

```python
def twice(fn):
    def wrapper():
        return fn() * 2
    return wrapper

@twice
def answer():
    return 21
print(answer())
```

**Вопрос:** Что выведет код и почему? Сначала ответь без запуска.

<details><summary>Показать ответ</summary>

Ожидаемый результат:

```text
42
```

После декорирования имя answer связано с wrapper, который вызывает исходную функцию.

Типичная ошибка мышления: `decorator`.

</details>

## Практика: Отладка

### Missing wraps

**Сценарий:** FastAPI/introspection видит wrapper signature.

**Критерии ответа:** functools.wraps сохраняет metadata и __wrapped__.

**Слабый ответ:** Сразу назвать инструмент без symptom, boundary и verification.

## Вопросы с собеседований

1. Что сохраняет functools.wraps при обёртывании функции?
2. Что увидит inspect.signature и меняется ли из-за этого вызов?

## Хорошие ответы

<details>
<summary>Сверить ответ</summary>

**Что сохраняет functools.wraps при обёртывании функции?**

Он переносит стандартные метаданные, например имя, документацию и аннотации, и добавляет ссылку __wrapped__ на оригинал.

**Что увидит inspect.signature и меняется ли из-за этого вызов?**

По умолчанию inspect.signature следует по __wrapped__ и показывает исходную сигнатуру. Сама обёртка по-прежнему принимает и пересылает аргументы своим кодом.

</details>

## Критерии хорошего ответа

- Перенос метаданных.
- Ссылка __wrapped__.
- Один пример с предсказанным и проверенным результатом.

## Задача

Реализуй `traced(function)` в `main.py`. Создай обёртку, которая передаёт все аргументы и возвращает исходный результат. Примени `functools.wraps(function)` и пометь именно обёртку атрибутом `traced = True`. Например, для функции `health`, возвращающей `{"status": "ok"}`, результат вызова и имя `health` сохраняются, а `health.traced` равно `True`.

## Шпаргалка

- `wraps` переносит стандартные метаданные и добавляет `__wrapped__`.
- `inspect.signature` обычно показывает сигнатуру исходной функции.
- Аргументы, результат, исключения и async-семантику сохраняет код wrapper.

## Источники

Материал написан своими словами и сверён с актуальными разделами официальной документации:

- [Python function definitions](https://docs.python.org/3.12/reference/compound_stmts.html#function-definitions)
- [functools](https://docs.python.org/3.12/library/functools.html)

Последняя проверка версий: **2026-08-27**.
