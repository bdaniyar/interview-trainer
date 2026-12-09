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

Английский ответ о небольшом учебном проекте.

```text
StudyHub helps students share study materials.
I implemented the upload endpoint and validated file metadata.
When an upload fails, the API does not publish the item.
I tested a successful upload and a rejected file.
I use async I/O for waiting and a short transaction for the final metadata update.
```

Каждое предложение несёт один факт. Последняя строка отделяет ожидание ввода-вывода от короткой записи. Для своей версии возьми только те свойства, которые реализованы в твоём коде.

## Типичные ошибки

Длинно перечислять инструменты или пересказывать описание команды. Замени список одной фразой о своём изменении и одной о тесте.

## Практика

На английском опиши один баг из проекта в трёх предложениях. Что видел пользователь, что ты исправил и как проверил?

<details>
<summary>Первая подсказка</summary>

Используй три начала: `When ...`, `I changed ...`, `I tested ...`.

</details>

<details>
<summary>Сверить ход рассуждения</summary>

Проверь, относится ли каждое предложение к одному наблюдению. Например, тест воспроизводит повтор загрузки и утверждает, что у клиента есть один доступный материал.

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
StudyHub helps students share study materials. I implemented the upload endpoint. I tested a valid file and a request with invalid metadata.
```

### Углубление / дополнительный вопрос

```text
When an upload fails, the API does not publish the item. I tested the failure response and checked that the item is missing from the published list.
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
