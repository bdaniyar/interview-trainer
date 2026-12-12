# AI9.3: где граф продолжает работу после подтверждения

В учебном расписании ассистент готовит уведомление о переносе семинара. Прежде чем его записать, он должен показать черновик сотруднику. Что произойдёт, если сотрудник отклонит текст? Будет ли граф заново готовить черновик?

## Сначала предскажи, потом запусти

Путь: `prepare → review → record` или `prepare → review → decline`. В `review` есть вызов `interrupt()`. Он отдаёт приложению вопрос и ставит выполнение на паузу. Возобновление с `Command(resume=...)` в том же треде передаёт решение внутрь этого вызова.

Из корня репозитория, в той же оболочке, где выполнена [установка закреплённых зависимостей P8](README.md) и задана переменная `P8_PYTHON`, выполни:

```bash
"$P8_PYTHON" -m projects.durable_langgraph_workflow.approval_demo approve
"$P8_PYTHON" -m projects.durable_langgraph_workflow.approval_demo reject
```

Перед запуском ответь: сколько раз в каждом результате появятся `prepare` и `review.enter`? Может ли `record` появиться до решения? Затем сравни `before_resume`, `after_resume` и `result`.

<details>
<summary>Сверить результат</summary>

До решения трасса содержит только `prepare` и `review.enter`. На продолжении `review` начинается с первой строки и ещё раз записывает `review.enter`. `prepare` уже завершён, поэтому не повторяется. `approve` приводит к `record`, `reject` — только к `decline`.

</details>

## Почему это важно

Если перед `interrupt()` отправить реальное уведомление, после продолжения тот же код может отправить его снова. Поэтому в этом упражнении до паузы есть только подготовка текста и учебная трасса. Даже действие после одобрения нельзя считать защищённым от повторных записей при сбое: в AI9.4 отдельно разберём стабильный ключ операции и поведение при повторном запуске.

В AI9.2 статическая пауза стояла **после** завершения `retrieve`. Здесь динамическая пауза находится **внутри** `review`. Пример использует `InMemorySaver` и два вызова в одном процессе. Он не демонстрирует восстановление после перезапуска, а команда в терминале играет роль решения оператора, не проверяет личность и не отправляет сообщения. Для сохранения между процессами смотри SQLite-демо из AI9.2.

**Самопроверка:** если вычисление перед паузой дорогое, куда перенести его, чтобы при возобновлении не повторять? Как это подтвердить по трассе?

[Первичный источник: LangGraph Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)

## Повторить с выходом процесса

В той же оболочке, где задан `P8_PYTHON`, запусти пример в новом файле базы:

```bash
APPROVAL_DB=$(mktemp -d)/approval.sqlite
"$P8_PYTHON" -m projects.durable_langgraph_workflow.approval_restart start "$APPROVAL_DB"
"$P8_PYTHON" -m projects.durable_langgraph_workflow.approval_restart approve "$APPROVAL_DB" --thread seminar-approval --operator mina --version 1
"$P8_PYTHON" -m projects.durable_langgraph_workflow.approval_restart approve "$APPROVAL_DB" --thread seminar-approval --operator mina --version 2
```

Сверь разные `pid`: первый процесс записал контрольную точку и вышел. Попытка подтвердить версию 1 вернёт `not_applied` и пустую трассу. Версия 2 запустит только `review.enter` и `record`, без повторного `prepare`. Повтори последнюю команду: результат уже записан, новых шагов нет. Чтобы проверить отказ, создай отдельный новый файл базы и замени последнюю команду на `reject`.

Что произойдёт, если часы при повторной проверке покажут более раннее время? Используй новый файл и сравни результаты двух процессов:

```bash
LATE_DB=$(mktemp -d)/late.sqlite
"$P8_PYTHON" -m projects.durable_langgraph_workflow.approval_restart start "$LATE_DB"
"$P8_PYTHON" -m projects.durable_langgraph_workflow.approval_restart approve "$LATE_DB" --thread seminar-approval --operator mina --version 2 --tick 120
"$P8_PYTHON" -m projects.durable_langgraph_workflow.approval_restart approve "$LATE_DB" --thread seminar-approval --operator mina --version 2 --tick 100
```

При первом разрешённом обращении в момент 120 приложение продолжает `review` с сигналом `expired`. Граф сохраняет этот исход в SQLite и завершается до `record`. В последнем процессе получится `status: expired` и пустая трасса. Он читает конечный checkpoint, поэтому показание часов 100 уже ничего не меняет.

Это последовательная лабораторная на одной фиксированной заявке: флаги оператора и учебного времени не являются аутентификацией, запись результата меняет только состояние графа, а параллельные решения и промышленный аудит здесь не моделируются. База отделена от упражнения AI9.2; формат его чекпоинтов не меняется.
