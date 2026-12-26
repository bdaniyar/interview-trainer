export type RetryInput = { key: 'k4' | 'k5'; n: 4 | 5; lost: boolean };
type Job = { id: number; key: string; n: number };

export function retryTrace(input: RetryInput) {
  const jobs: Job[] = [];
  function submit(key: string, n: number, lost: boolean) {
    const existing = jobs.find(job => job.key === key);
    // Only n varies. The queue's other fingerprint inputs use the API defaults.
    const status: 201 | 200 | 409 = !existing ? 201 : existing.n === n ? 200 : 409;
    const job = existing ?? { id: jobs.length + 1, key, n };
    if (!existing) jobs.push(job);
    return { status, client: lost ? null : status, job: status === 409 ? null : job.id } as const;
  }
  const first = submit('k4', 4, input.lost);
  const second = submit(input.key, input.n, false);
  const effects = jobs.map(({ id, n }) => {
    let sum = 0;
    for (let i = 1; i <= n; i++) sum += i * i;
    return { id, sum };
  });
  return { attempts: [first, second], jobs, effects };
}

export function retryPlan(input: RetryInput) {
  const { attempts, jobs } = retryTrace(input);
  const second = attempts[1].status;
  const explanation = {
    200: 'Ключ уже занят, отпечаток запроса совпадает. API возвращает прежний id. Ещё одной строки в jobs нет.',
    409: 'Ключ уже занят, но n изменилось. Отпечаток другой, поэтому API возвращает конфликт. Задание J1 остаётся прежним.',
    201: 'У k5 свой ключ. Даже если тело то же, ограничение уникальности по ключу разрешает вставить J2.',
  };
  return {
    question: 'Какой статус получит клиент на повтор и сколько строк будет в jobs?',
    options: ['200 · 1 строка', '201 · 2 строки', '409 · 1 строка'],
    answer: `${second} · ${jobs.length} ${jobs.length === 1 ? 'строка' : 'строки'}`,
    steps: [
      {
        title: 'API фиксирует J1',
        why: 'В транзакции сервер сохраняет ключ k4, отпечаток запроса и задание. COMMIT уже прошёл. Клиент ещё ждёт ответ.',
      },
      {
        title: input.lost ? 'Ответ потерялся' : 'Ответ доставлен',
        why: input.lost
          ? 'Клиенту неизвестен id. Потеря ответа после COMMIT не отменяет запись. Следующий запрос использует только выбранные ключ и тело.'
          : 'Клиент знает id задания J1. Сервер проверит следующую отправку по ключу и отпечатку независимо от доставки ответа.',
      },
      { title: `Повтор с ключом ${input.key}`, why: explanation[second] },
      {
        title: 'Worker записывает сумму квадратов',
        why: 'В effects результат уникален по id задания. Это не гарантия exactly-once для внешней доставки. Получатель должен отдельно распознавать повторы.',
      },
    ],
    tryNext: input.key === 'k5'
      ? 'Верни k4 и замени n на 5. Что защитит исходную запись от перезаписи?'
      : 'Отправь те же данные с k5. Сможет ли один отпечаток предотвратить создание второй работы?',
  };
}
