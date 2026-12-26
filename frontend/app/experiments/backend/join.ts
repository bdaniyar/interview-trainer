export const statuses = ['paid', 'new', 'cancelled'] as const;
type Status = typeof statuses[number];
export type JoinInput = {
  placement: 'on' | 'where' | 'or';
  status: Status;
  extra: boolean;
};

// Public shop-v1 rows. Keep the two inputs separate so a missing pair
// produces NULLs in the result without manufacturing an order.
export const orders = [
  { id: 10, user: 1, status: 'paid' },
  { id: 11, user: 1, status: 'cancelled' },
  { id: 12, user: 2, status: 'paid' },
  { id: 13, user: 2, status: 'paid' },
  { id: 14, user: 4, status: 'new' },
] as const;

export function users({ extra }: JoinInput) {
  return extra ? [1, 2, 3, 4, 5] : [1, 2, 3, 4];
}

type Pair = { user: number; order: number | null; status: Status | null };

export function joinRows(input: JoinInput, step = 3): Pair[] {
  return users(input).flatMap((user): Pair[] => {
    const matches: Pair[] = orders
      .filter(o => o.user === user && (step === 1 || input.placement !== 'on' || o.status === input.status))
      .map(o => ({ user, order: o.id, status: o.status }));
    if (step >= 2 && matches.length === 0) matches.push({ user, order: null, status: null });
    if (step < 3 || input.placement === 'on') return matches;
    return matches.filter(row => row.status === input.status || (input.placement === 'or' && row.order === null));
  });
}

export function joinFilter({ placement, status }: JoinInput) {
  const predicate = `o.status = '${status}'`;
  if (placement === 'on') return 'AND ' + predicate;
  return 'WHERE ' + predicate + (placement === 'or' ? ' OR o.id IS NULL' : '');
}

function report(input: JoinInput) {
  const rows = joinRows(input);
  return `Всего ${rows.length} · с NULL ${rows.filter(row => row.order === null).length}`;
}

export function joinPlan(input: JoinInput) {
  const { placement, status } = input;
  const on = placement === 'on';
  const missing = users(input).filter(id => !orders.some(o => o.user === id)).join(' и ');
  const nulls = joinRows(input, 2).filter(row => row.order === null).map(row => row.user);
  const excluded = orders.filter(o => o.status !== status).map(o => o.id);
  const unselected = users(input)
    .filter(id => orders.some(o => o.user === id) && !orders.some(o => o.user === id && o.status === status))
    .join(' и ');
  return {
    question: 'Сколько строк вернёт запрос и в скольких order_id будет NULL?',
    options: (['where', 'or', 'on'] as const).map(placement => report({ ...input, placement })),
    answer: report(input),
    steps: [
      {
        title: 'Подбираем пары по id',
        why: `Сравним o.user_id с u.id. У покупателя 2 две пары. Пока без пары — ${missing}. Это логические шаги, план PostgreSQL может отличаться.`,
      },
      {
        title: 'LEFT JOIN сохраняет левую сторону',
        why: (on ? `ON исключает заказы ${excluded.join(', ')} по статусу. ` : 'В ON нет условия по статусу. ')
          + `Для каждого покупателя без подходящей пары добавляется строка с NULL справа. Их id — ${nulls.join(', ')}.`,
      },
      {
        title: on ? 'После JOIN нет WHERE' : 'WHERE пропускает только TRUE',
        why: on
          ? `В отчёте все покупатели. У покупателей с id ${unselected} есть заказы, но ни один не подошёл. NULL появился в отчёте, сама таблица orders не менялась.`
          : `Заказы ${excluded.join(', ')} дают FALSE. `
            + (placement === 'or'
              ? `Проверка o.id IS NULL сохраняет ${missing}. Для id ${unselected} уже нашлись пары, после WHERE замены с NULL не будет.`
              : `Для id ${missing} сравнение NULL с '${status}' даёт UNKNOWN. Обе причины убирают строки без замены.`),
      },
    ],
    tryNext: placement === 'or'
      ? 'Перенеси фильтр в ON. Что изменится для покупателя с заказами другого статуса?'
      : `Выбери ${on ? 'WHERE' : 'ON'} и сравни покупателя 3 с покупателем ${status === 'new' ? '1' : '4'}.`,
  };
}
