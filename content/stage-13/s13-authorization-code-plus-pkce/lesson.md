# Authorization Code + PKCE

Клиент начал вход через браузер и ждёт возврата одной конкретной операции. Нужно связать обратный вызов с начатой операцией и код — с клиентом, который начал обмен.

## Учебные цели

- Проверь на примере свой ответ на вопрос «Что связывает PKCE?».
- Сопоставь два параллельных входа с ответами и проверь повторный callback.

## Теория

### Что это

PKCE связывает код авторизации с временным секретом клиента `code_verifier`. До перехода в браузер клиент вычисляет `code_challenge`. Для метода S256 это SHA-256 от ASCII-строки verifier, закодированный в Base64URL без заполнения.

### Как работает

Клиент сохраняет verifier и значение state для начатого обмена. На authorize endpoint он передаёт challenge и метод S256. При возврате проверяет state в контексте текущего обмена. Затем через TLS обменивает код, предъявляя исходный verifier, а сервер проверяет соответствие challenge. Ожидаемый redirect URI проверяется по настройкам клиента и требованиям потока.

### Важный нюанс / ограничение

Verifier и state живут в рамках одного запуска обмена и не попадают в логи. Для рабочих интеграций используй библиотеку OAuth/OIDC и правила соответствующего профиля, включая настройку redirect, защиту от подмены контекста и проверку издателя при работе с несколькими серверами. Пример вычисляет параметры и проверяет состояние локально.

## Модель понимания

Разделяй открытый challenge, локальный verifier и состояние одной операции обмена.

## Что нужно знать на Junior

### Обязательно

Код авторизации связывается с временным verifier, от которого был вычислен challenge в начале потока.

### Полезно

Клиент должен завершить именно тот обмен, который начал, используя сохранённые state и verifier.

## Примеры кода

Запусти `main.py` кнопкой **Run**. Если в редакторе сохранён черновик, нажми **Открыть пример** для запуска в отдельном файле.

```python
import base64
import hashlib
import secrets

def s256(verifier):
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")

def callback_matches(expected_state, received_state):
    return received_state is not None and secrets.compare_digest(
        expected_state.encode("ascii"), received_state.encode("utf-8")
    )

verifier = secrets.token_urlsafe(32)
state = secrets.token_urlsafe(32)
challenge = s256(verifier)
assert len(challenge) == 43
# Публичная пара из RFC 7636, приложение B.
example = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
assert s256(example) == "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"
assert callback_matches(state, received_state=state)
assert not callback_matches(state, received_state=None)
print("сформирован challenge S256, callback без state отклонён")
```

Сравнение с известным результатом из RFC проверяет само вычисление S256. Одна длина 43 не выявила бы ошибку в выборе входных байтов. При отсутствии state в callback функция возвращает `False`. Настоящий provider и token endpoint не вызываются.

## Типичные ошибки

Использовать одну временную пару для нескольких независимых входов или логировать verifier.

## Практика

В одной учебной сессии ждут два входа. Для A сохранены `state_a` и `verifier_a`, для B — другая пара. Сначала возвращается callback с `state_b`, затем приходит такой же callback ещё раз. Предскажи, сколько раз клиент начнёт обмен, какой verifier понадобится и какая операция останется в ожидании. Проверь журнал из одних меток операций, без кодов и секретов.

<details>
<summary>Подсказка</summary>

После успешного сопоставления убери из ожидающих только использованную запись. Что найдёт повторный поиск?

</details>

<details>
<summary>Сверить результат</summary>

Один раз выбран B с его собственным verifier. При повторе B уже отсутствует. A всё ещё ждёт. Допиши этот фрагмент к примеру. Список `selected` фиксирует выбор перед обменом. Сетевого обмена нет.

```python
state_a, state_b = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
verifier_a, verifier_b = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
pending = {state_a: ("A", verifier_a), state_b: ("B", verifier_b)}
selected = []

for received in (state_b, state_b):
    attempt = pending.pop(received, None)
    if attempt is not None:
        label, saved = attempt
        assert label == "B" and saved == verifier_b
        selected.append(label)

assert pending == {state_a: ("A", verifier_a)}
print(selected)
assert selected == ["B"]
```

</details>

## Вопросы с собеседований

1. Что связывает PKCE?
2. Зачем проверять контекст callback?

## Хорошие ответы

<details>
<summary>Сверить формулировки</summary>

**Что связывает PKCE?**

Код авторизации связывается с временным verifier, от которого был вычислен challenge в начале потока.

**Зачем проверять контекст callback?**

Клиент должен завершить именно тот обмен, который начал, используя сохранённые state и verifier.

</details>

## Критерии хорошего ответа

Объясни две связи. Клиент связывает возврат с ожидающей операцией через state. Сервер сверяет преобразованный verifier с challenge при обмене кода. Чем опасна одна общая ячейка для двух запусков?

## Задача

Добавь в конец последовательности возврат с `state_a`. До Run назови порядок двух выбранных операций и остаток в `pending`. Измени ожидания для A и B и проверь, что у каждой свой verifier.

## Шпаргалка

### Краткий конспект

- Разделяй открытый challenge, локальный verifier и состояние одной операции обмена.
- Неподходящий callback не должен обращаться к token endpoint.

## Источники

- [RFC 7636 — Proof Key for Code Exchange](https://www.rfc-editor.org/rfc/rfc7636)
- [RFC 7636, приложение B — пример S256](https://www.rfc-editor.org/rfc/rfc7636#appendix-B)
- [RFC 6749, раздел 4.1.2 — возврат state](https://www.rfc-editor.org/rfc/rfc6749#section-4.1.2)
