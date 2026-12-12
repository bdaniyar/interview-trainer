# R5 · AI10.1–AI10.3

11 декабря 2026 года, Codex Cloud, Python 3.12.14. Выполнены три учебных комплекта по готовности сервиса, фоновой индексации, кэшу и квотам. Эталоны прошли все 47 тестов. Check отклонил все три заготовки и три специально изменённых решения. Открытые примеры из текста выполнены отдельно. Проверка структуры, условий задачи и скрытия ответов прошла.

## Run и Check

| Урок | Run и открытый пример | Check |
| --- | --- | --- |
| [AI10.1 · Контракты, конфигурация и SLO](../content/ai-stage-10/ai10-production-ai-contracts/lesson.md) | Заготовка вернула `not_implemented`. Эталон выбрал `grounded`, вернул `ready=true` и `offline_fixture`, включил в публичную конфигурацию режим и версии. Открытый пример напечатал `API: 99.5%` и `Качество: 80%`. | 16/16 у эталона, 0/16 у заготовки. Пропуск проверки готовности провайдера дал 15/16. |
| [AI10.2 · Фоновая индексация](../content/ai-stage-10/ai10-ai-background-jobs/lesson.md) | Заготовка вернула `not_implemented`. Эталон переключил поиск на `v2` после второго запуска и подготовки пакетов `[0, 1]`. Открытый пример с хешами напечатал `True` при перестановке полей, затем `False` при смене версии. | 16/16 у эталона, 0/16 у заготовки. Преждевременная активация неполного индекса дала 11/16. |
| [AI10.3 · Кэш, квота и стоимость](../content/ai-stage-10/ai10-ai-cache-and-quota/lesson.md) | Заготовка сохранила ключ после смены ACL и вывела остаток 5. Эталон изменил ключ и вывел `reserved`, `pending_reconciliation`, `denied`, `settled`, остаток 3. Открытый пример показал `[True, True]`, когда два потока одновременно проверяли один свободный слот. | 15/15 у эталона, 0/15 у заготовки. Удаление ревизии ACL из ключа дало 14/15. |

## Редакторская проверка

За точность, ясность, мысленную модель, последовательность, примеры, применимость и практику каждому уроку выставлено 4/5. Примеры и практика подтверждены прогонами выше. Ясность, ход обучения и применимость оценены по тексту и контрактам. Наблюдения за самостоятельной работой учащегося в этот прогон не входили.

| Урок | Точность и мысленная модель | Ясность, последовательность и применимость |
| --- | --- | --- |
| AI10.1 | Настройка, наличие поддерживаемого маршрута, готовность зависимостей и квота проверяются по отдельности. Из исходной конфигурации публикуются только разрешённые поля. | Знакомый из AI9.7 сценарий ответа развивается до выбора адаптера и раздельных показателей API, качества и доступа. |
| AI10.2 | Из таблицы попыток видно, почему старые события игнорируются, а новая версия доступна только после всех пакетов и активации. | После контракта сервиса учащийся воспроизводит сбой между пакетами и удерживает прежнюю видимую версию при повторе или отмене. |
| AI10.3 | Права и версии влияют на ключ. Атомарный допуск даёт один последний слот, неизвестный расход удерживает резерв до сверки. | Сцена с последним доступным слотом объясняет, зачем конкурентным запросам общее состояние. Урок ведёт от версии индекса к бюджету и диагностике расходов. |

Актуальность AI10.1 и AI10.2 оценена на 4/5 по официальным исходникам. Прямые ссылки из метаданных не открылись из облака. Готовность сверена по реализации Kubernetes, ошибки API и выборку для оценки — по SDK и OpenAI Evals. Для индексации проверены подтверждение задач, повторы, сессии AsyncSession и видимость транзакций PostgreSQL. [Kubernetes](https://github.com/kubernetes/kubernetes/blob/v1.34.1/pkg/kubelet/prober/prober_manager.go) · [OpenAI Python SDK](https://github.com/openai/openai-python/blob/main/README.md) · [OpenAI Evals](https://github.com/openai/evals/blob/main/docs/build-eval.md) · [Celery 5.5.3](https://github.com/celery/celery/blob/v5.5.3/docs/userguide/tasks.rst) · [SQLAlchemy](https://github.com/sqlalchemy/sqlalchemy/blob/main/doc/build/orm/extensions/asyncio.rst) · [PostgreSQL 17](https://github.com/postgres/postgres/blob/REL_17_STABLE/doc/src/sgml/advanced.sgml)

Актуальность AI10.3 оценена на 4/5 по сверке атомарного выполнения Redis Lua и блокировок Python 3.12. Публичная страница тарифов из этой среды не открылась. Все числа внутри примера синтетические. [Redis Lua](https://github.com/redis/docs/blob/main/content/develop/programmability/eval-intro.md) · [Python 3.12 Lock](https://github.com/python/cpython/blob/3.12/Doc/library/threading.rst)

## Повторить из корня репозитория

Нужны Python 3.12 и pytest. Для заготовки ожидается код 1, для эталона — 0.

```sh
for lesson in ai10-production-ai-contracts ai10-ai-background-jobs ai10-ai-cache-and-quota; do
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
