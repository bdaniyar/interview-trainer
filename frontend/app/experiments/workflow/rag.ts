import type { Plan } from '../Experiment';

export const searchModes = {
  hit: 'Расписание первым',
  noisy: 'Номер зала первым',
  missing: 'Расписания нет в индексе',
  denied: 'Расписание закрыто по ACL',
};
export type Search = { mode: keyof typeof searchModes; k: number; budget: number };
export const initialSearch: Search = { mode: 'hit', k: 2, budget: 5 };

// Like the public example, reserve the prompt, IDs and reply separately.
// Only complete UTF-8 excerpts consume the remaining budget.
const corpus = [
  { id: 'b', field: 'closing', text: '18:00' },
  { id: 'a', field: 'room', text: 'зал 4' },
  { id: 'c', field: 'floor', text: '2' },
] as const;

const outcomes = {
  ok: 'Ответ со ссылкой',
  lost: 'Нужного факта нет в выдаче',
  full: 'Факт не вошёл в контекст',
};

export function search({ mode, k, budget }: Search) {
  const index = corpus
    .filter(row => !(row.id === 'b' && mode === 'missing'))
    .map(row => {
      const allowed = row.id !== 'b' || mode !== 'denied';
      const score = row.id === 'b' ? (mode === 'noisy' ? 70 : 95) : row.id === 'a' ? 80 : 25;
      const text = allowed ? row.text : '';
      return { ...row, text, allowed, score, size: new TextEncoder().encode(text).length };
    });
  const hits = index.filter(row => row.allowed).sort((a, b) => b.score - a.score).slice(0, k);
  let remaining = budget;
  const decisions = hits.map(row => {
    const fits = row.size <= remaining;
    if (fits) remaining -= row.size;
    return { ...row, fits };
  });
  const context = decisions.filter(row => row.fits);
  const support = context.find(row => row.field === 'closing');
  // The local template needs a closing time. Never fill the gap from the index.
  const reply = support ? `${support.text} [${support.id}]` : null;
  const answer = reply ? outcomes.ok : hits.some(row => row.field === 'closing') ? outcomes.full : outcomes.lost;
  return { index, hits, decisions, context, remaining, reply, answer };
}

export function ragPlan(input: Search): Plan {
  const { hits, decisions, remaining, reply, answer } = search(input);
  const reason = {
    hit: 'Расписание получило наибольший балл.',
    noisy: 'Совпадение по слову «зал» подняло место выше времени.',
    missing: 'В индексе нет расписания. Увеличение top-k его не вернёт.',
    denied: 'ACL исключил b до отбора top-k. Закрытая запись не занимает место.',
  };
  const skipped = decisions.filter(row => !row.fits).map(row => row.id);
  return {
    question: 'Что произойдёт с ответом о времени?',
    options: Object.values(outcomes),
    answer,
    steps: [
      { title: 'Retrieval · доступ и ранг', why: `${reason[input.mode]} В выдаче по порядку — ${hits.map(row => row.id).join(', ')}.` },
      { title: 'Context · только целые фрагменты',
        why: (skipped.length ? `Пропускаем ${skipped.join(', ')} из-за размера. Проверяем каждый следующий блок. ` : 'Все отобранные блоки поместились. ')
          + `Остаток в байтах — ${remaining}.` },
      { title: reply ? 'Ответ с проверяемым источником' : 'Недостаточно данных',
        why: reply ? 'В контексте есть время. Локальная функция берёт его и ID из одной записи.'
          : 'В контексте нет времени закрытия. Останавливаемся до вызова функции ответа, даже если знаем номер зала.' },
    ],
    tryNext: 'Поставь первым номер зала и выдели 5 байт. Что изменится при переходе от top-1 к top-2?',
  };
}
