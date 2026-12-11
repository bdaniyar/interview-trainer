# R5 · AI10.4–AI10.7

11 декабря 2026 года, Codex Cloud, Python 3.12.14. В изолированных каталогах выполнены четыре комплекта по наблюдаемости, миграции модели, восстановлению и приёмке. Эталоны прошли все 66 тестов. Check отклонил четыре заготовки и четыре специально изменённых решения. Открытые примеры извлечены из текста уроков и запущены отдельно. Проверка структуры, условий задачи и скрытия ответов для всех четырёх комплектов прошла.

## Run и Check

| Урок | Run на заготовке и на эталоне | Check |
| --- | --- | --- |
| [AI10.4 · Задержка и трассировка](../content/ai-stage-10/ai10-ai-observability/lesson.md) | Заготовка вывела `5 200` и входные запросы. У эталона прогретая задержка дала `n=2, p50=40, p95=90`, TTFT — `n=1, p50=25, p95=25`. Расход — 36 известных токенов и один запрос с неизвестным расходом. | 17/17 у эталона, 0/17 у заготовки. Подстановка максимума вместо процентиля дала 13/17. |
| [AI10.5 · Миграция модели и CI](../content/ai-stage-10/ai10-model-migration-ci/lesson.md) | Заготовка вывела `['access-check']`. Эталон отклонил кандидата с `quality_regression` в сценарии `no-access` и сохранил `release-10` с моделью `reader-1`. | 13/13 у эталона, 0/13 у заготовки. Пропуск регрессии по отдельному сценарию дал 12/13. |
| [AI10.6 · Развёртывание и восстановление](../content/ai-stage-10/ai10-ai-deployment-recovery/lesson.md) | Заготовка вывела `documents 0` и `chunks 1`. Эталон вернул `blocked` и `stale_layers={"cache": 1}`. Версии и контрольные запросы совпали с ожиданиями. | 15/15 у эталона, 0/15 у заготовки. Пропуск пересечения с актуальными удалениями дал 13/15. |
| [AI10.7 · Приёмка и техническая защита](../content/ai-stage-10/ai10-production-capstone-review/lesson.md) | Заготовка вывела `False` для 26 из 30 при пороге 87%. В проверочном примере эталон сохранил отказ приёмки с единственным условием `agent`. | 21/21 у эталона, 0/21 у заготовки. Пропуск запрета на нарушение политики дал 19/21. |

## Редакторская проверка

По восьми критериям каждому уроку выставлено 4/5. Примеры и практика подтверждены прогонами выше. Ясность, ход обучения и применимость оценены по тексту и контрактам. Наблюдения за самостоятельной работой учащегося в этот прогон не входили.

| Урок | Точность и мысленная модель | Ясность, последовательность и применимость |
| --- | --- | --- |
| AI10.4 | Интуиция процентиля проверена на двух задержках. TTFT, полный интервал и неизвестный расход имеют разные поля. | После событий потока и квот учащийся выводит прогноз, затем сопоставляет его с безопасной сводкой. |
| AI10.5 | Проверка возможности предшествует сравнению. Один потерянный отказ блокирует выпуск при неизменном среднем балле. | Замороженная выборка связывает наблюдаемость с решением о выпуске, пробной подачей трафика и откатом. |
| AI10.6 | Слой без сведений и предъявленный пустой слой обрабатываются отдельно. Проверка учитывает копии документа и актуальные отметки об удалении. | Учащийся переносит манифест релиза в сценарий восстановления, сверяет версию, срок возврата и контрольные запросы. |
| AI10.7 | Все отчёты привязаны к одному выпуску. Порог поиска сравнивается целыми числами, нарушение политики и повторный эффект блокируют приёмку. | Учащийся собирает результаты предыдущих шести уроков и объясняет поведение проекта на новом условии. |

Актуальность проверена по восьми первоисточникам. Все ссылки вернули HTTP 200. Для AI10.4 сверены контракт спанов и способ чтения завершённых спанов из памяти. Для AI10.5 — синтаксис CI, SDK и сборка наборов оценки. Для AI10.6 — жизненный цикл тома, доступ сервисов к секретам и подходы к резервному копированию. Для AI10.7 повторно сверены оценка, запуск CI и работа с томами. [OpenTelemetry Trace API](https://github.com/open-telemetry/opentelemetry-specification/blob/main/specification/trace/api.md) · [Экспортёр OpenTelemetry](https://github.com/open-telemetry/opentelemetry-python/blob/main/opentelemetry-sdk/src/opentelemetry/sdk/trace/export/in_memory_span_exporter.py) · [GitHub Actions](https://github.com/github/docs/blob/main/content/actions/reference/workflows-and-actions/workflow-syntax.md) · [OpenAI Python SDK](https://github.com/openai/openai-python) · [OpenAI Evals](https://github.com/openai/evals/blob/main/docs/build-eval.md) · [Docker volumes](https://github.com/docker/docs/blob/main/content/manuals/engine/storage/volumes.md) · [Compose secrets](https://github.com/compose-spec/compose-spec/blob/master/09-secrets.md) · [PostgreSQL 17 backup](https://github.com/postgres/postgres/blob/REL_17_STABLE/doc/src/sgml/backup.sgml)

## Повторить из корня репозитория

Нужны Python 3.12 и pytest. Проверь Run в обеих версиях, затем запусти Check на тех же локальных тестах. Для заготовки ожидается код 1, для эталона — 0.

```sh
for lesson in ai10-ai-observability ai10-model-migration-ci \
    ai10-ai-deployment-recovery ai10-production-capstone-review; do
    bundle="$PWD/content/ai-stage-10/$lesson"
    (cd "$bundle/starter" && python -B main.py)
    (cd "$bundle/solution" && python -B main.py)
    (cd "$bundle/starter" && PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
        python -B -m pytest -o addopts= -q -p no:cacheprovider "$bundle/tests")
    (cd "$bundle/solution" && PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
        python -B -m pytest -o addopts= -q -p no:cacheprovider "$bundle/tests")
done
```

Команды проверяют учебный Python. Проверка Chromium, сохранённых черновиков и XP после перезапуска, Docker Runner и живой инфраструктуры P9 остаётся частью общего приёмочного отчёта. [Руководство P9](../projects/study_materials_ai_backend/README.md)
