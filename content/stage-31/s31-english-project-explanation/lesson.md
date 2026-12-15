# English project explanation

На англоязычном интервью тебя просят открыть проект и объяснить маршрут запроса. Короткие предложения помогают удержать техническую точность и вовремя перейти к деталям.

## Учебные цели

- Дать понятное объяснение проекта и личного вклада на английском.
- Описать один компромисс и тест простыми фразами.

## Теория

### Что это

Сначала дай собеседнику предмет разговора. Назови пользователя, действие и результат. Затем покажи, что сделал именно ты и чем это проверил.

### Как работает

Начни со схемы `users → action → result`. Для своего изменения выбери глагол `added`, `implemented`, `fixed` или `tested`. Объясни один отказ через `when` и один компромисс через `because`.

### Важный нюанс / ограничение

Сохраняй названия API и точные статусы из проекта. Если не знаешь, как перевести термин, опиши действие короткой фразой. Учебный масштаб обозначай прямо.

## Модель понимания

Purpose → own change → failure behavior → evidence. В PR те же элементы читаются как what changed, why и how tested.

## Что нужно знать на Junior

### Обязательно

Показать один HTTP-маршрут, свой вклад и тест обычного или аварийного сценария.

## Примеры кода

Представь учебный API материалов. Для рассказа о своём проекте выбери только те изменения, которые можешь показать в конкретном коммите.

```text
Our demo app helps students share study materials.
I added a metadata check to POST /materials.
When the title is missing, the API rejects the upload before publication.
I tested a successful upload and a rejected file.
I use async I/O for waiting and a short transaction for the final metadata update.
```

Каждое предложение несёт один факт. Последняя строка отделяет ожидание ввода-вывода от короткой записи. Для своей версии возьми только те свойства, которые реализованы в твоём коде.

## Типичные ошибки

Длинно перечислять инструменты или пересказывать описание команды. Замени список одной фразой о своём изменении и одной о тесте.

## Практика

Исходно опубликован только материал 5. Учебный `POST /materials` для материала 7 вернул `422` из-за пустого заголовка. После этого `GET /materials` показывает `[5, 7]`. На английском опиши ошибку, предложи изменение и назови проверку. Почему проверки одного статуса недостаточно?

<details>
<summary>Первая подсказка</summary>

Используй три начала для наблюдения и плана проверки. `When ...`, `I would change ...`, `I would test ...`.

</details>

<details>
<summary>Сверить ход рассуждения</summary>

Вариант ответа о предполагаемой правке.

```text
When the title was empty, the API returned 422 but still published the item.
I would validate the title before publishing.
I would check that the API returns 422 and the published list still contains only item 5.
```

Пока исправление только предложено, используй `I would`. Скажи `I fixed` после изменения и успешного повторного теста. Сравнение всего списка выявит и ошибочную публикацию, и потерю материала 5.

</details>

## Вопросы с собеседований

### Основной вопрос

Could you describe your backend project and one part you implemented?

### Дополнительный вопрос

How did you handle a failed upload, and what did you test?

## Хорошие ответы

### Короткий ответ

Начни с пользователя, затем назови свой вклад и проверку.

### Нормальный ответ уровня Junior

```text
Our demo app helps students share study materials. I added a metadata check to POST /materials. I tested a valid file and a request with invalid metadata.
```

### Углубление / дополнительный вопрос

```text
When the title is missing, the API rejects the upload before publication. I tested the failure response and checked that the item is missing from the published list.
```

## Критерии хорошего ответа

- В английском ответе понятны назначение и личный вклад.
- Назван конкретный тест.
- Назван сценарий отказа.
- Тест проверяет наблюдаемый результат.

## Задача

Запиши 45 секунд устного рассказа. Затем сократи его до трёх строк для описания PR: change, reason, tests.

## Шпаргалка

Собери рассказ из пользовательского действия, своего изменения, сценария сбоя и теста.

## Источники

- [GitHub · Creating a pull request](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/creating-a-pull-request)
- [Pythoria · Как защищать проект](/?lesson=s00-kak-zaschischat-proekt)
- [Pythoria · StudyHub и границы подтверждённого опыта](/?lesson=s32-studyhub-in-60-seconds)
