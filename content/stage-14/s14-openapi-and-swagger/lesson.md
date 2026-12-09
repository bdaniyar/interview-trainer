# OpenAPI and Swagger

> [!IMPORTANT]
> **P0 · вероятность на интервью: high · 12 минут.** FastAPI явно встречался в 9/18, любой Python web framework — в 16/18.

Фронтенд генерирует клиент для API. Найди имя операции и описание полей в фактической схеме.

Фронтенд генерирует клиент для API. Найди имя операции и описание полей в фактической схеме.

## Учебные цели

- Читать тип ответа и идентификатор операции из OpenAPI.
- Различать OpenAPI и Swagger UI.

## Теория

### Что это

OpenAPI — структурированный документ с контрактом API. Swagger UI делает этот контракт доступным через интерфейс браузера.

### Как работает

FastAPI собирает схему из маршрутов, моделей и объявленных метаданных. JSON обычно доступен на `/openapi.json`, UI — на `/docs`. `operation_id` задаёт `operationId` в документе.

### Где используется в backend

Генератор SDK использует схему. Смена стабильного идентификатора может поменять видимое клиенту имя метода без смены URL.

### Важный нюанс / ограничение

Пример в схеме поясняет допустимый вариант, а рабочее поведение подтверждает отдельный HTTP-тест.

## Модель понимания

В схеме начни с `paths`, выбери путь и HTTP-метод. Модель данных открой в `components.schemas`.

## Что нужно знать на Junior

### Обязательно

- маршруты и модели дают схему
- /openapi.json
- Swagger UI визуализирует

## Примеры кода

Сохрани пример в отдельном файле, например `demo.py`, и запусти `python demo.py` в окружении проекта с FastAPI 0.116.1, Pydantic 2.11.7 и HTTPX 0.28.1. `TestClient` выполняет запросы к приложению в памяти.

```python
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

class ProductView(BaseModel):
    name: str = Field(examples=["Notebook"])

app = FastAPI()

@app.get("/catalog", response_model=ProductView, operation_id="read_catalog")
def catalog():
    return {"name": "Notebook"}

client = TestClient(app)
schema = client.get("/openapi.json").json()
print(schema["paths"]["/catalog"]["get"]["operationId"])
print(schema["components"]["schemas"]["ProductView"]["properties"]["name"]["examples"])
print(client.get("/docs").status_code)
```

Ожидаемый вывод:

```text
read_catalog
['Notebook']
200
```

## Типичные ошибки

Исправить пример в документации, забыв проверить запускаемую операцию. Ожидания клиента могут разойтись с реальным ответом.

## Практика

**A · Предсказание.** Что поменяет новый `operation_id`?

**B · Найди ошибку.** Что потеряет сгенерированный клиент после смены идентификатора?

**D · Самостоятельная проверка.** Добавь обязательное поле и сравни схему с фактическим результатом.

## Вопросы с собеседований

### Основной вопрос

Как FastAPI получает OpenAPI и что показывает Swagger UI?

### Дополнительный вопрос

Зачем следить за стабильностью operationId?

Сначала ответь вслух или запиши ответ, затем сравни с примером.

## Хорошие ответы

### Короткий ответ

FastAPI формирует документ из маршрутов и типов, Swagger UI его показывает.

### Нормальный ответ уровня Junior

> Маршрут объявляет типы, статусы и описание. Клиент читает контракт в OpenAPI и может сгенерировать код. Реальные ответы проверяются отдельно.

### Углубление / дополнительный вопрос

Генераторы часто используют `operationId` для имени функции и могут поменять интерфейс при его смене.

## Критерии хорошего ответа

### Что обязательно упомянуть

- маршруты и модели дают схему
- /openapi.json
- Swagger UI визуализирует

### Частые неправильные ответы

- «Swagger UI выполняет бизнес-валидацию».
- «Пример в схеме автоматически становится новым ответом маршрута».

## Задача

Добавь второй элемент в `examples` для поля `name`. Проверь оба значения в `/openapi.json` и отдельным запросом подтверди, что обработчик по-прежнему возвращает одну запись.

<details><summary>Первая подсказка</summary>

Открой секцию `components.schemas` для модели.

</details>

<details><summary>Сверить ход рассуждения</summary>

Пример схемы и тело ответа проверяются двумя разными HTTP-запросами.

</details>

## Шпаргалка

- OpenAPI — документ, Swagger UI — интерфейс его просмотра.
- `operationId` является частью контракта клиента.
- Самопроверка. Почему удачный пример в OpenAPI не заменяет тест отправленного ответа?

## Источники

- [Tutorial · metadata](https://fastapi.tiangolo.com/tutorial/metadata/)
- [Tutorial · schema extra example](https://fastapi.tiangolo.com/tutorial/schema-extra-example/)
- [Advanced · path operation advanced configuration](https://fastapi.tiangolo.com/advanced/path-operation-advanced-configuration/)

Документация сверена с поведением FastAPI 0.116.1 в окружении проекта. Дата проверки: **2026-12-09**.
