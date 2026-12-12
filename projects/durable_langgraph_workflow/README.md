# P8 · Durable LangGraph Workflow

Сервис прочитал расписание и завершил процесс до подготовки ответа. В этой практике новый процесс продолжает с сохранённого шага. Пройди [AI9.1](../../content/ai-stage-09/ai09-langgraph-state-model/lesson.md) и [AI9.2](../../content/ai-stage-09/ai09-checkpoint-persistence/lesson.md), затем проверь это на локальном SQLite. Граф читает только синтетическое расписание.

## Запуск из корня репозитория

Подготовь отдельное окружение с Python 3.12 и uv. Lock-файл фиксирует версии и хеши. Первая установка использует индекс пакетов или готовый кэш.

```sh
P8_WORK=$(mktemp -d)
uv venv --python 3.12 "$P8_WORK/venv"
P8_PYTHON="$P8_WORK/venv/bin/python"
uv pip sync --python "$P8_PYTHON" --require-hashes projects/durable_langgraph_workflow/requirements.txt
P8_DB="$P8_WORK/checkpoints.sqlite3"

"$P8_PYTHON" -m projects.durable_langgraph_workflow start "$P8_DB" \
  --new --actor north-alice --topic schedule > "$P8_WORK/start.json"
cat "$P8_WORK/start.json"

P8_THREAD=$("$P8_PYTHON" -c 'import json, sys; print(json.load(sys.stdin)["thread_id"])' < "$P8_WORK/start.json")
"$P8_PYTHON" -m projects.durable_langgraph_workflow resume "$P8_DB" \
  --actor north-alice --thread-id "$P8_THREAD"
```

Первая команда сохраняет состояние и полностью завершается. Во второй Python открывает тот же файл с новым экземпляром `SqliteSaver`. Сверь одинаковый `thread_id` и разные `pid`.

| Поле | Первый процесс | Второй процесс |
| --- | --- | --- |
| `status` | `paused` | `answered` |
| `next` | `["answer"]` | `[]` |
| `events` | `["retrieved"]` | `["retrieved", "answered"]` |
| `read_calls` | 1 | 0 |
| `answer` | `null` | «Семинар начинается в 10:00.» |

`read_calls` считает обращения к источнику в текущем процессе. Повторный `resume` возвращает ранее сохранённый ответ и те же события с нулём новых чтений. Для нового запуска в этом же стенде используй `start` без `--new`. Он выдаст новый идентификатор.

## Что происходит при восстановлении

1. `retrieve` читает запись для выбранной учебной личности, обновляет скалярный `status` и отдаёт новое событие `retrieved`. Условное ребро выбирает `answer` или `abstain`.
2. Статическая точка остановки `compile(interrupt_after=["retrieve"])` сохраняет значения и следующий узел через `SqliteSaver`. Режим `durability="sync"` дожидается записи состояния. Версия прикладных полей хранится как `state_version`.
3. Второй процесс сверяет право `notes:read`, организацию и владельца в таблице `p8_threads`. Только затем он читает `get_state(config)` с серверным `thread_id`. Для чужой и неизвестной записи ответ одинаковый — `thread_unavailable`.
4. Для поддерживаемого checkpoint с ожидаемым узлом второй процесс вызывает `invoke(None, config)`. Запланированный узел заменяет `status` и добавляет одно событие. `Annotated[list[Event], operator.add]` объединяет части списка, поэтому в снимке остаётся `retrieved`. Скалярный статус хранит последнее значение.

При отсутствии или неизвестной версии checkpoint у своей записи получается `checkpoint_unavailable`. Команда продолжения принимает только идентификатор выполнения. Таблица владельцев и сохранённые данные остаются в выделенном файле лаборатории. Значение `--actor` выбирает синтетическую личность в локальном CLI. Рабочий сервис получил бы её через собственную аутентификацию.

Снимок относится к конкретному выполнению. Для долгоживущих данных приложения применяется отдельный слой хранения и собственные правила доступа. Здесь проверен переход через сохранённую границу после чтения, при последовательных вызовах. Сбой до записи последнего шага и повтор внешнего действия выделены в дальнейшую практику AI9.4. AI9.3 добавляет отдельную остановку для решения оператора.

## Самопроверка

Запусти новый thread с темой `parking`. Предскажи следующий узел и события до и после продолжения. Затем попробуй продолжить первоначальный thread как `south-alice` и объясни, почему сервис останавливается до чтения checkpoint.

<details>
<summary>Подсказка</summary>

Для `parking` в фикстуре нет записи. При проверке владельца участвовали и субъект, и организация.

</details>

<details>
<summary>Сверить наблюдения</summary>

До продолжения граф ждёт `abstain`. После него статус — `insufficient_evidence`, события — `retrieved`, затем `abstained`. У `south-alice` совпадает имя, но другая организация. CLI возвращает `thread_unavailable` с кодом 2.

</details>

## Проверки и версии

```sh
"$P8_PYTHON" -m pytest -o addopts='' -q projects/durable_langgraph_workflow/tests
```

Тесты запускают разные Python-процессы для обеих ветвей с запретом сетевых соединений. Они проверяют число чтений, порядок сохранённых событий, изоляцию нескольких threads, отказ до обращения к saver при чужом владельце или отзыве доступа. Для своей записи проверяются отсутствующее, повреждённое и неподдерживаемое состояние. Проверка файла защищает от случайного открытия другой SQLite базы.

Подтверждённые версии — CPython 3.12.14, LangGraph 1.2.25, langgraph-checkpoint 4.3.2, langgraph-checkpoint-sqlite 3.1.3 и SQLite 3.53.1. Версия SQLite зависит от сборки Python.

- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api) и [persistence](https://docs.langchain.com/oss/python/langgraph/persistence).
- [Durability modes](https://docs.langchain.com/oss/python/langgraph/durable-execution) и [SqliteSaver 3.1.3](https://pypi.org/project/langgraph-checkpoint-sqlite/3.1.3/).

## Следующая практика

[Пауза внутри узла и подтверждение](AI9_APPROVAL_PRACTICE.md): сначала предскажи трассу, затем запусти LangGraph с одобрением и отказом. Это отдельный пример в одном процессе.

В AI9.4 проверь другое окно сбоя: учебный провайдер успевает сохранить запись, а клиент не получает квитанцию. Тест `test_replay_process_boundary.py` запускает следующий Python-процесс с тем же ключом и проверяет, что он получает старую квитанцию, а запись остаётся одна. Это отдельная модель провайдера, без внешнего сервиса и без обещания exactly-once для LangGraph.
