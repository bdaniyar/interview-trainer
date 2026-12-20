"""Public lesson projection only. Never load markdown, tests, solutions or practice banks."""
from fastapi import HTTPException

from .index_routes import SPECS
from .sql_content import REGISTRY
from .transaction_routes import TASKS

# These older graded lessons have a generic description and sometimes an outdated
# task_title. Keep the public requirements explicit instead of scraping worked examples.
SHORT_TASKS = {
    "async-await": "Получи пользователя и его роли последовательно. Собери профиль, не меняя исходные данные.",
    "gather": "Выполни независимые запросы конкурентно и верни результаты в порядке входных идентификаторов.",
    "decorators": "Напиши декоратор проверки роли. Запрети вызов без нужной роли и сохрани метаданные функции.",
    "positional-only": "Задай способ передачи ресурса и параметров страницы в build_page_query. Проверь их границы.",
    "s02-comprehensions": "Собери непустые нормализованные адреса активных пользователей. Сохрани порядок и повторы.",
    "s02-dict": "Построй индекс записей по id. Отклони повторный id и оставь входной список без изменений.",
    "s02-set-and-frozenset": "Нормализуй строки с правами доступа и верни неизменяемое множество непустых значений.",
    "s02-sorting": "Упорядочь копию событий по убыванию created_at. Сохрани порядок событий с одинаковым временем.",
    "s03-decorator-factory-and-decorator-arguments": (
        "Реализуй декоратор повторов с лимитом попыток, фильтром исключений и уведомлением перед повтором."
    ),
    "s04-try-except-else-finally": "Разбери необязательное целое число. Учти отсутствие значения, bool и ошибку преобразования.",
    "s05-classmethod-and-staticmethod": "Создай пользователя из словаря с проверкой id и нормализацией email. Учти подклассы.",
    "s08-blocking-code-inside-async-code": "Вызови блокирующую I/O-функцию вне цикла событий и передай ей аргументы.",
    "s08-sync-concurrency-and-parallelism": "Смоделируй длительность последовательных и конкурентных ожиданий без реальных пауз.",
    "s08-threads-vs-processes-vs-async": "Ограничь число одновременных асинхронных вызовов и сохрани порядок результатов.",
    "s08-timeouts": "Ограничь время ожидания операции. Не подавляй отмену, таймаут и другие исключения.",
    "s14-exception-handlers": "Зарегистрируй обработчик DomainConflict для приложения с маршрутом GET /conflict.",
    "s14-middleware": "Верни X-Request-ID в ответе. Сохрани непустой входящий идентификатор или создай новый.",
    "s14-path-parameters": "Добавь GET /users/{user_id} с проверкой положительного целого идентификатора.",
    "s14-query-parameters": "Добавь в GET /items параметры страницы offset и limit с проверкой границ.",
    "s14-request-bodies": "Прими JSON брони в POST /bookings. Проверь номер комнаты и количество гостей.",
    "s14-response-models": "Ограничь публичный ответ GET /users/me полями id и email из внутренней записи.",
    "s14-routes-and-routers": "Добавь в существующее приложение FastAPI маршрут GET /health и проверь его ответ.",
    "s14-yield-dependencies": "Реализуй зависимость для GET /resource. Проследи получение и освобождение ресурса.",
    "s15-field-validators": "Нормализуй email перед проверкой LoginInput. Проверь обе части адреса и число символов @.",
    "s15-model-validators": "Проверь в BookingPeriod, что окончание периода позже его начала.",
    "s11-mvcc-basics": "Увеличь остаток для id=1 на единицу и верни id и новый остаток.",
    "s10-data-modification": "Переведи только заказ 10 в статус paid. Верни id и status. Учти отсутствие заказа.",
    "s11-booking-concurrency": (
        "Забронируй комнату 1 при наличии места. Используй маркер REQUEST_KEY. Учти одновременные запросы и повтор ключа."
    ),
}


def public_lesson(meta: dict, kind: str, *, with_code: bool = False, with_check: bool = False) -> dict[str, str]:
    slug = meta["slug"]
    if meta.get("content_status", "complete") != "complete":
        raise HTTPException(404, "Урок не опубликован.")
    if with_code and kind not in {"python", "sql", "transaction", "index"}:
        raise HTTPException(422, "В этом уроке нет встроенного редактора.")
    if with_check and not (meta["has_task"] or kind in {"sql", "index"} or slug in TASKS):
        raise HTTPException(422, "В этом уроке нет Check.")

    goal = meta.get("why_it_matters")
    if not goal or goal.startswith("Помогает объяснить "):
        goal = "Научиться объяснять на примерах " + ", ".join(meta["topics"][:3])

    if kind == "sql":
        task = REGISTRY[meta["id"]].prompt
    elif kind == "index":
        task = SPECS[slug].prompt
    elif slug in SHORT_TASKS:
        task = SHORT_TASKS[slug]
    elif "· Обучение:" in meta["description"]:
        task = f"Приведи пример применения темы «{meta['title']}» в backend."
    else:
        task = meta["description"]
        if meta.get("task_title"):
            task = f"{meta['task_title']}. {task}"
    return {"title": meta["title"][:120], "goal": goal[:300], "task": task[:500]}
