# Профиль G: реальный LangChain, локальная модель (AI7.1–AI7.2)

Запускай из корня Pythoria. Python 3.12 и uv:

```sh
uv venv --python 3.12 .venv-langchain
uv pip sync --python .venv-langchain/bin/python --require-hashes tools/langchain_verify/requirements.txt
.venv-langchain/bin/python -m pytest -o addopts='' tools/langchain_verify
```

Установка окружения скачивает зависимости, тесты не используют API провайдера. Они запрещают
разрешение внешних адресов и подключение через socket; клиент провайдера не создаётся.
Не передавай ключи. Поддержка Python 3.12 проверена на Linux x86-64; отдельного запуска
на macOS ARM64 не было. Runner зависимости не менялись.

Адаптер принимает внедрённый `BaseChatModel` и реализует существующие `Generation` /
`ProviderEvent` P1. Тестовая модель наследует настоящий класс LangChain и формирует
реальные объекты сообщений. Детерминированный текст подтверждает путь исполнения, а не
качество живой модели; клиент провайдера при иной интеграции закрывает вызывающий код.
Адаптер не повторяет запросы, ставит один дедлайн, закрывает поток и не подставляет
нулевые счётчики. Поздний отказ не может отозвать уже выданные дельты: клиент должен
помечать частичный вывод, пока не пришёл терминальный результат.

- [LangChain v1 migration](https://docs.langchain.com/oss/python/migrate/langchain-v1):
  namespace, что вынесено в classic и версия API.
- [Messages](https://docs.langchain.com/oss/python/langchain/messages):
  роли, content blocks и usage metadata.
- [PyPI release](https://pypi.org/project/langchain/1.5.2/):
  зафиксированный релиз; установленный langchain-core 1.9.2.

Версии документации и локальная проверка сверены 8 декабря 2026. Неполнота и отказ
сопоставляются по проверенным формам, не по всем форматам всех провайдеров.
