# Настройка CORS в FastAPI

Портал читал список материалов через GET. Разработчик добавил собственный заголовок `X-Request-ID`, чтобы находить запрос в логах. Теперь в журнале API иногда виден только OPTIONS. Почему до GET дело не дошло?

## Учебные цели

- Воспроизвести запрос браузера на предварительное разрешение и проверить ответ FastAPI.
- По заголовкам и числу вызовов определить, на каком шаге остановился запрос.

## Теория

### Что это

В 13.13 обычный GET мог дойти до сервера сразу. Здесь адреса портала и API различаются, а клиент хочет передать дополнительный заголовок. Браузеру сначала понадобится **preflight** — предварительный запрос OPTIONS, если подходящего разрешения ещё нет в его кэше.

### Как работает

`CORSMiddleware` — слой перед маршрутами FastAPI. Для предварительного запроса он сопоставляет три части обращения с конфигурацией.

| Что отправляет браузер | Что проверяет middleware |
| --- | --- |
| `Origin` | Разрешён ли источник страницы в `allow_origins` |
| `Access-Control-Request-Method` | Есть ли запланированный метод в `allow_methods` |
| `Access-Control-Request-Headers` | Допустимы ли дополнительные заголовки с учётом `allow_headers` |

Если разрешение получено, браузер может отправить основной запрос. На нём уже выполняется обработчик маршрута. Для чтения результата JavaScript браузер проверяет и заголовки основного ответа.

### Где используется в backend

Разрешай адрес интерфейса со схемой, хостом и портом, без пути страницы. Для запросов с cookie укажи конкретные источники вместо `*`, включи `allow_credentials=True` на сервере и `credentials: "include"` в междоменном `fetch`. Учитывай правила отправки самой cookie из 13.16.

### Важный нюанс / ограничение

Успешный preflight не доказывает даже существование маршрута. Слой CORS может ответить ещё до выбора обработчика. Проверять авторизацию конкретного пользователя нужно на основном запросе.

## Модель понимания

На чистом запуске ожидаем цепочку `OPTIONS → разрешение → GET → обработчик → ответ`. Если предварительный запрос отклонён, браузер останавливается до GET. Зафиксируем количество вызовов обработчика, чтобы различить эти случаи.

## Что нужно знать на Junior

### Обязательно

Воспроизведи точный origin, метод и дополнительные заголовки. Успешный ответ на GET из терминала проверяет маршрут, но сам по себе не проверяет браузерный сценарий.

## Примеры кода

Скопируй код в `main.py` и нажми **Run** (Python 3.12, FastAPI 0.116.1, HTTPX 0.28.1). Проверка выполняется внутри процесса. `TestClient` сам не строит preflight, поэтому оба запроса выписаны явно. Здесь публичный маршрут без cookie.

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.testclient import TestClient

portal = "https://portal.example"
app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=[portal],
                   allow_methods=["GET"], allow_headers=["X-Request-ID"])
calls = []

@app.get("/items")
def items():
    calls.append("GET")
    return ["Python"]

with TestClient(app) as client:
    for origin in (portal, "https://other.example"):
        probe = client.options("/items", headers={
            "Origin": origin,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "x-request-id",
        })
        print("OPTIONS", probe.status_code,
              probe.headers.get("access-control-allow-origin"), len(calls))

    reply = client.get("/items", headers={"Origin": portal, "X-Request-ID": "lesson"})
    print("GET", reply.status_code, reply.json(),
          reply.headers.get("access-control-allow-origin"), len(calls))
```

```text
OPTIONS 200 https://portal.example 0
OPTIONS 400 None 0
GET 200 ['Python'] https://portal.example 1
```

В первой строке все три условия выполнены. Во второй отличается только origin. Starlette, которую использует FastAPI, в этом случае возвращает 400 без разрешающего заголовка. Обе проверки обошлись без вызова `items`. Для разрешённого портала мы отдельно отправили GET — только он добавил запись в `calls`.

## Типичные ошибки

Использовать один статус или один заголовок как доказательство успеха. Если origin разрешён, но запрошенный метод запрещён, middleware может вернуть 400 **вместе** с `Access-Control-Allow-Origin`.

## Практика

Сохрани адреса и замени значение `Access-Control-Request-Method` в цикле на POST. Сравни статус, `Access-Control-Allow-Origin` и число вызовов для портала с исходным запуском. Почему последний GET в этом файле всё равно выполняется?

<details>
<summary>С чего начать</summary>

Сопоставь значение `Access-Control-Request-Method` со списком `allow_methods`. В ответе посмотри ещё и `Access-Control-Allow-Methods`.

</details>

<details>
<summary>Проверить порядок</summary>

Найди в коде условие, которое связывало бы `client.get` с результатом `client.options`. Кто обычно отвечает за эту связь?

</details>

<details>
<summary>Сверить разбор</summary>

Для портала получится `OPTIONS 400 https://portal.example 0`. Источник разрешён, POST запрещён. Браузер не отправил бы такой POST. Последний GET написан нами отдельно и выполняется независимо. Возврати GET в предварительном запросе перед следующей задачей.

</details>

## Вопросы с собеседований

### Основной вопрос

Что проверяется в CORS preflight?

### Дополнительный вопрос

Является ли CORS заменой авторизации?

## Хорошие ответы

В OPTIONS браузер сообщает origin, метод и дополнительные заголовки. Middleware сравнивает их с правилами API. Если браузер получает разрешение, он может отправить основной запрос.

**Дополнительный вопрос.** CORS не даёт пользователю права на операцию. Сервер отдельно проверяет личность и доступ к данным, включая обращения клиентов вне браузера.

## Критерии хорошего ответа

Покажи, при каком запросе запускается обработчик. Различай проверку конфигурации в `TestClient` и решение браузера отправить запрос или предоставить ответ странице.

## Задача

Добавь `http://localhost:5173` к разрешённым origin. Сравни предварительные запросы для портов 5173 и 5174. Запиши статус и заголовок для каждого. В этом уроке самопроверка через Run, автоматического Check нет.

<details>
<summary>Первая подсказка</summary>

Полный адрес включает схему и порт. Путь вроде `/items` относится к ресурсу.

</details>

<details>
<summary>Вторая подсказка</summary>

Список разрешений создаётся при настройке приложения. Чтобы проверить его, подставь оба адреса в цикл запросов.

</details>

<details>
<summary>Сверить результаты</summary>

С `allow_origins=[portal, "http://localhost:5173"]` первый адрес даст 200 и `http://localhost:5173`, второй — 400 и `None`. Оба счётчика остаются нулевыми до отдельного GET.

</details>

## Шпаргалка

### Краткий конспект

Для preflight проверь origin, метод и заголовки. Затем отдельно проверь фактический маршрут. Какой результат получишь при разрешённом OPTIONS и отсутствующем GET?

## Источники

- [FastAPI 0.116.1 — CORS](https://github.com/fastapi/fastapi/blob/0.116.1/docs/en/docs/tutorial/cors.md).
- [Starlette 0.47.3 — CORSMiddleware](https://github.com/Kludex/starlette/blob/0.47.3/starlette/middleware/cors.py) — формирование ответа на preflight.
- [MDN — CORS](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS) — поведение браузера.
