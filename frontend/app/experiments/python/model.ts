export const bindings = { alias: 'b = a', shallow: 'b = a.copy()', deep: 'b = deepcopy(a)' };
type Target = 'outer' | 'inner';
export type CopyInput = { binding: keyof typeof bindings; first: Target; second: Target | 'skip' };
type Nested = [number[], ...number[]];

export const list = (items: number[] | Nested) => JSON.stringify(items).replaceAll(',', ', ');
export const append = (target: Target, value: number) => `${target === 'outer' ? 'b' : 'b[0]'}.append(${value})`;

function mutations({ first, second }: CopyInput): Target[] {
  return second === 'skip' ? [first] : [first, second];
}

// Preserve object identity in each snapshot. A new run always starts from an untouched list.
export function copyState(input: CopyInput, step: number) {
  const a: Nested = [[1, 2], 3];
  if (step === 0) return { a, b: null };
  const b: Nested = input.binding === 'alias' ? a : [...a];
  if (input.binding === 'deep') b[0] = [...a[0]];
  mutations(input).slice(0, step - 1).forEach((target, index) => {
    const object = target === 'inner' ? b[0] : b;
    object.push(4 + index);
  });
  return { a, b };
}

export function copyPlan(input: CopyInput) {
  const changes = mutations(input);
  const { a, b } = copyState(input, changes.length + 1);
  const options = (['deep', 'shallow', 'alias'] as const).map(binding =>
    list(copyState({ ...input, binding }, changes.length + 1).a));
  return {
    question: 'Что покажет print(a) в конце?',
    options: [...new Set(options)],
    answer: list(a),
    steps: [
      {
        title: bindings[input.binding],
        why: {
          alias: 'Присваивание даёт списку второе имя. Обе стрелки ведут к одному объекту.',
          shallow: 'Новый внешний список хранит прежние ссылки. По индексу 0 оба списка ведут к одному объекту.',
          deep: 'deepcopy создал здесь два новых списка. Даже по индексу 0 у копии свой объект.',
        }[input.binding],
      },
      ...changes.map((target, i) => {
        const inner = target === 'inner';
        const shared = inner ? a[0] === b?.[0] : a === b;
        const value = i + 4;
        return {
          title: append(target, value),
          why: `append меняет ${inner ? 'вложенный список b[0]' : 'внешний список b'} на месте. ` +
            (shared ? `Список общий, поэтому ${value} видно и через ${inner ? 'a[0]' : 'a'}.`
              : `У ${inner ? 'a[0]' : 'a'} свой список, поэтому ${value} видно только через b.`),
        };
      }),
    ],
    tryNext: input.binding === 'shallow'
      ? 'Выбери deepcopy(a). Через какое имя теперь видно изменение вложенного списка?'
      : 'Выбери a.copy() и добавь по числу на каждый уровень. Какое из них увидит a?',
  };
}

export type DefaultInput = { bucket: '[]' | 'None'; calls: number; explicit: boolean };

export function callCode({ explicit }: DefaultInput, index: number) {
  return `${'abcd'[index]} = add(${index + 1}${explicit && index === 1 ? ', []' : ''})`;
}

export function callState(input: DefaultInput, step: number) {
  // The first step executes def. Keep live references separate from snapshots taken at return.
  const saved: number[] | null = step > 0 && input.bucket === '[]' ? [] : null;
  const objects: number[][] = saved ? [saved] : [];
  const records = [];
  for (let i = 0; i < Math.min(input.calls, step - 1); i++) {
    const bucket = input.explicit && i === 1 ? [] : saved ?? [];
    if (!objects.includes(bucket)) objects.push(bucket);
    bucket.push(i + 1);
    records.push({ ref: objects.indexOf(bucket) + 1, printed: [...bucket], current: bucket });
  }
  return { objects, records };
}

export function defaultPlan(input: DefaultInput) {
  const { records } = callState(input, input.calls + 1);
  const all = records.map((_, i) => i + 1);
  const answer = list(records[0].current);
  const shared = input.bucket === '[]';
  return {
    question: 'Что покажет print(a) после последнего вызова?',
    options: [...new Set([list([1]), list(all), list([input.calls]), list(all.filter(value => value !== 2))])],
    answer,
    steps: [
      {
        title: 'Выполняется def',
        why: shared
          ? 'Python вычисляет [] один раз и сохраняет ссылку на список №1 в функции.'
          : 'Функция хранит None. Строка bucket = [] в теле пока не выполнялась.',
      },
      ...records.map(({ ref, printed }, i) => ({
        title: callCode(input, i),
        why: (input.explicit && i === 1
          ? 'Второй аргумент передан явно. append меняет этот пустой список.'
          : shared
            ? 'Аргумент пропущен. Функция берёт список №1, сохранённый при def.'
            : 'Проверка bucket is None сработала. Этот вызов создал свой список.') +
          (i > 0 ? ` ${ref === records[0].ref ? 'Теперь' : 'По-прежнему'} a = ${list(ref === records[0].ref ? printed : records[0].printed)}.` : ''),
      })),
    ],
    tryNext: shared
      ? 'Переключись на None. Сколько списков появится за три вызова?'
      : 'Выбери [] и передай отдельный список во второй вызов. Что будет в a после третьего?',
  };
}

export const services = { A: 'Цена', B: 'Остаток', C: 'Доставка' };
export type Job = keyof typeof services;
export type Delays = Record<Job, number>; // Integer tenths of a second.
export const jobs = Object.keys(services) as Job[];
export const seconds = (ticks: number) => `${(ticks / 10).toFixed(1).replace('.', ',')} с`;

export function timeline(delays: Delays) {
  let sum = 0;
  const sequential = jobs.map(job => {
    const start = sum;
    sum += delays[job];
    return { job, start, end: sum };
  });
  const concurrent = jobs.map(job => ({ job, start: 0, end: delays[job] }));
  const longest = Math.max(...Object.values(delays));
  // Equal durations share one instant. Python doesn't guarantee a tie-breaking order.
  const times = [...new Set([0, ...sequential.map(t => t.end), ...concurrent.map(t => t.end)])].sort((a, b) => a - b);
  const events = times.map(time => ({
    time,
    done: concurrent.filter(t => t.end === time).map(t => t.job),
    next: sequential.find(t => t.start === time)?.job,
  }));
  return { sequential, concurrent, sum, longest, events, results: concurrent.map(t => t.job) };
}

export function gatherPlan(input: Delays) {
  const { events, sum, longest } = timeline(input);
  const shortest = Math.min(...Object.values(input));
  return {
    question: 'Сколько времени в этой модели займёт await gather(A, B, C)?',
    options: [...new Set([shortest, longest, sum])].map(seconds),
    answer: seconds(longest),
    steps: events.map(({ time, done, next }) => {
      if (time === 0) return {
        title: 'Старт обоих сценариев',
        why: 'В первом сценарии ждём A. Во втором gather планирует все три корутины. Пока одна ждёт I/O, цикл событий запускает другие.',
      };
      if (time === sum) return {
        title: 'Последний await завершён',
        why: `Последовательно задержки сложились до ${seconds(sum)}. В gather они перекрылись, хватило ${seconds(longest)}. Список следует порядку аргументов.`,
      };
      const progress = done.length ? `В gather ${done.length === 1 ? 'завершилась задача' : 'завершились задачи'} ${done.join(', ')}. ` : '';
      const waiting = time === longest ? 'Теперь gather возвращает список в порядке аргументов. ' : '';
      const starting = next ? `В последовательном варианте только сейчас начинается ${next}.` : '';
      return { title: seconds(time), why: (progress + waiting + starting).trim() };
    }),
    tryNext: shortest === longest
      ? 'Уменьши задержку одной задачи. Как изменится общее время каждого сценария?'
      : 'Увеличь задержку самой быстрой задачи. Когда изменится общее время gather?',
  };
}
