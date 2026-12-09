# CORS

Интерфейс и API работают на разных origin. Браузеру нужно разрешить JavaScript одного интерфейса читать ответы API. Настроим разрешение для конкретного адреса.

## Учебные цели

- Проверь на примере свой ответ на вопрос «Что проверяет CORS?».
- Примени механизм к задаче из практики и объясни ограничение.

## Теория

### Что это

Origin определяется схемой, хостом и портом. CORS — протокол заголовков, с помощью которого сервер сообщает браузеру, может ли код другого origin получить доступ к ответу.

### Как работает

Для запроса, который требует предварительного согласования, браузер отправляет OPTIONS с `Origin`, запрашиваемым методом и заголовками. Сервер объявляет допустимые origin, методы и заголовки. Для запросов с cookies используй конкретный origin и соответствующую настройку credentials. Заголовок `Vary: Origin` помогает кэшу различать ответы, когда они зависят от origin.

### Важный нюанс / ограничение

Для некоторых запросов браузер не делает preflight. Наличие или отсутствие права читать ответ не заменяет серверную аутентификацию, авторизацию и CSRF-политику. Клиент вне браузера также не полагается на CORS. In-process тест проверяет сами заголовки, а не поведение браузера.

## Модель понимания

Разделяй предварительный запрос, основной запрос и доступ JavaScript к ответу.

## Что нужно знать на Junior

### Обязательно

Условия, при которых браузер разрешает JavaScript одного origin читать ответ другого.

### Полезно

Проверки доступа выполняет само API по его контракту, независимо от заголовков CORS.

## Примеры кода

```python
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.middleware.cors import CORSMiddleware

frontend = "https://app.example.test"
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[frontend],
    allow_credentials=True,
    allow_methods=["GET"],
    allow_headers=["X-Request-ID"],
)
with TestClient(app) as client:
    headers = {"Access-Control-Request-Method": "GET",
               "Access-Control-Request-Headers": "x-request-id"}
    allowed = client.options("/notes", headers={**headers, "Origin": frontend})
    denied = client.options("/notes", headers={**headers, "Origin": "https://other.example.test"})
    assert allowed.status_code == 200
    assert allowed.headers["Access-Control-Allow-Origin"] == frontend
    assert allowed.headers["Access-Control-Allow-Credentials"] == "true"
    assert denied.status_code == 400
    assert "Access-Control-Allow-Origin" not in denied.headers
print("разрешён только origin настроенного интерфейса")
```

Проследи четыре наблюдения: успешный preflight, точный origin, credentials и отсутствие разрешающего заголовка у второго клиента.

## Типичные ошибки

Доверять Origin как идентификатору пользователя или как праву на запись.

## Практика

Порт интерфейса поменяли с 3000 на 3001, остальные части origin не изменились. Что проверить перед расширением списка разрешений?

<details>
<summary>Подсказка</summary>

Origin учитывает порт. Раздели сетевую доступность API и право JavaScript читать ответ.

</details>

<details>
<summary>Сверить результат</summary>

Подтверди, что новый адрес относится к разрешённому интерфейсу. Обнови точный origin, затем проверь положительный и отрицательный preflight, не выключая самостоятельные проверки API.

</details>

## Вопросы с собеседований

1. Что проверяет CORS?
2. Гарантирует ли CORS авторизацию API?

## Хорошие ответы

<details>
<summary>Сверить формулировки</summary>

**Что проверяет CORS?**

Условия, при которых браузер разрешает JavaScript одного origin читать ответ другого.

**Гарантирует ли CORS авторизацию API?**

Проверки доступа выполняет само API по его контракту, независимо от заголовков CORS.

</details>

## Критерии хорошего ответа

Назови исходное состояние, объясни следующий шаг и опиши наблюдаемый результат для примера этого урока. Укажи, при каком изменении входа или контекста результат будет другим.

## Задача

Реши сценарий из раздела «Практика» и объясни ожидаемое наблюдение своими словами. Затем измени ровно одно условие и проверь свой прогноз.

## Шпаргалка

### Краткий конспект

- Разделяй предварительный запрос, основной запрос и доступ JavaScript к ответу.
- Явно тестируй комбинацию origin, метода, заголовков и credentials.

## Источники

- [MDN — Cross-Origin Resource Sharing](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS)
