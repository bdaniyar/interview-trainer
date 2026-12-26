import type { Plan } from '../Experiment';

export const stops = {
  early: 'До записи факта',
  saved: 'После записи факта',
  drafted: 'После записи черновика',
  done: 'После завершения',
};
export const sources = {
  T: 'Снимок T',
  U: 'Снимок U',
  chat: 'Только чат T',
  other: 'T от чужого имени',
};
export type Restart = { stop: keyof typeof stops; source: keyof typeof sources };
export const initialRestart: Restart = { stop: 'saved', source: 'T' };
export const nodes = ['retrieve', 'draft', 'show'] as const;
type Node = typeof nodes[number];
type Thread = 'T' | 'U';
type Snapshot = { thread: Thread; next: Node | null; fact?: string; draft?: string };
const facts = { T: 'D3', U: 'D8' };
export const questions = { T: 'Когда заезд?', U: 'Когда выезд?' };

function execute(state: Snapshot): Snapshot {
  switch (state.next) {
    case 'retrieve': return { ...state, fact: facts[state.thread], next: 'draft' };
    case 'draft': return { ...state, draft: `День ${state.fact?.slice(1)}`, next: 'show' };
    case 'show': return { ...state, next: null };
    case null: return state;
  }
}

// One pending node per checkpoint, like the lesson's JSON example.
// Every write replaces a snapshot. Uncommitted changes die with the process.
export function checkpointTrace({ stop, source }: Restart) {
  const initial: Snapshot = { thread: 'T', next: 'retrieve' };
  const saved: Record<Thread, Snapshot> = {
    T: initial,
    U: { thread: 'U', next: 'show', fact: 'D8', draft: 'День 8' },
  };
  let live: Snapshot | null = initial;
  let process: 1 | 2 | null = 1;
  let reads = 0;
  let resumed: Node | null = null;
  const frame = (title: string, why: string) => ({
    title, why, process, live, saved: { ...saved }, reads, resumed,
  });
  const frames = [frame('Старт', 'В T сохранён только вход. У U уже готов свой черновик.')];
  live = execute(live);
  reads++;
  frames.push(frame('retrieve · поиск', 'Процесс нашёл D3. Пока факт есть только в памяти, снимок T всё ещё указывает на retrieve.'));
  if (stop !== 'early') {
    saved.T = live;
    frames.push(frame('Запись T', 'Сохранили D3 и следующий узел draft. В чат попал только вопрос.'));
    if (stop === 'drafted' || stop === 'done') {
      live = execute(live);
      saved.T = live;
      frames.push(frame('draft · запись черновика', 'Черновик сохранён в T. До показа ответа он не появится в чате.'));
    }
    if (stop === 'done') {
      live = execute(live);
      saved.T = live;
      frames.push(frame('show · ответ отправлен', 'Граф завершён. В этом JSON пустой план обозначен null.'));
    }
  }
  live = null;
  process = null;
  frames.push(frame('Процесс остановлен', 'Оперативная память очищена. Снимки и чаты остались в хранилище.'));
  process = 2;
  if (source === 'chat' || source === 'other') {
    frames.push(source === 'chat'
      ? frame('Нет плана выполнения', 'В чате нет поля next. Новый запуск с вопросом не восстановит позицию в графе.')
      : frame('Доступ закрыт', 'Проверка владельца идёт до чтения. Знание thread_id не даёт права получить снимок.'));
  } else {
    live = { ...saved[source] };
    resumed = live.next;
    frames.push(frame(`Чтение ${source}`, !resumed
      ? 'Следующих узлов нет. Повторно отправлять готовый ответ не нужно.'
      : source === 'U' ? 'Это другой thread. Из U загружены его черновик и следующий узел, T не изменится.'
        : `Берём next из последнего снимка T. ${live.fact ? 'Сохранённый факт уже доступен.' : 'D3 потерян, поиск придётся повторить.'}`));
    while (live.next) {
      const node: Node = live.next;
      if (node === 'retrieve') reads++;
      live = execute(live);
      saved[source] = live;
      frames.push(frame(`${node} · процесс 2`, {
        retrieve: 'Поиск повторился и записал D3. Повторное выполнение узла возможно при сбое до записи.',
        draft: 'Составили черновик по сохранённому факту и записали его вместе с планом show.',
        show: `В чате ${source} появился ответ «${live.draft}». Первый узел после перезапуска — ${resumed}. Поисков за опыт — ${reads}.`,
      }[node]));
    }
  }
  return frames;
}

export function restartPlan(input: Restart): Plan {
  const [, ...steps] = checkpointTrace(input);
  const none = 'Продолжения нет';
  return {
    question: 'С какого узла начнёт второй процесс?',
    options: [...nodes, none],
    answer: steps[steps.length - 1].resumed ?? none,
    steps,
    tryNext: 'Останови T до записи факта. В какой момент второй поиск станет лишним? Что произойдёт при чтении U?',
  };
}
