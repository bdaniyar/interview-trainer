export type BookingInput = {
  afterAdd: 'none' | 'flush' | 'update' | 'refresh';
  finish: 'commit' | 'rollback';
};

type Frame = {
  action: 'add' | 'flush' | 'UPDATE' | 'refresh' | 'commit' | 'rollback';
  sql: string[];
  state: 'pending' | 'persistent' | 'expired' | 'transient';
  id: number | null;
  room: number | null;
  row: number | null;
  reader: number | null;
};

export function bookingTrace({ afterAdd, finish }: BookingInput) {
  const frames: Frame[] = [];
  let id: number | null = null;
  let room = 301;
  let row: number | null = null;
  function record(action: Frame['action'], sql: string[], state: Frame['state']) {
    const expired = state === 'expired';
    frames.push({
      action, sql, state, row, id: expired ? null : id, room: expired ? null : room,
      reader: action === 'commit' ? row : null,
    });
  }
  record('add', [], 'pending');
  if (afterAdd !== 'none') {
    id = 1;
    row = room;
    record('flush', ['INSERT'], 'persistent');
    if (afterAdd !== 'flush') {
      row = 302;
      record('UPDATE', ['UPDATE'], 'persistent');
      if (afterAdd === 'refresh') {
        room = row;
        record('refresh', ['SELECT'], 'persistent');
      }
    }
  }
  if (finish === 'commit') {
    const pending = id === null;
    if (pending) row = room;
    record('commit', pending ? ['INSERT', 'COMMIT'] : ['COMMIT'], 'expired');
  } else {
    row = null;
    record('rollback', id === null ? [] : ['ROLLBACK'], 'transient');
  }
  return frames;
}

export function rooms(value: number | null) {
  return value === null ? '[]' : `[${value}]`;
}

function explain(frame: Frame) {
  switch (frame.action) {
    case 'add':
      return 'В сессии A объект ждёт вставки. У сессии уже есть логическая транзакция, но в базу она пока ничего не отправила.';
    case 'flush':
      return 'INSERT вернул id = 1. Строка есть в транзакции A. На другом соединении B пока видит пустой список.';
    case 'UPDATE':
      return 'Текстовый SQL меняет комнату на 302 в строке A. Объект Python всё ещё хранит 301. Память объекта и строка разошлись.';
    case 'refresh':
      return 'SELECT внутри A читает собственное изменение. В объекте теперь 302. Транзакция открыта, для B строка пока скрыта.';
    case 'commit':
      return (frame.sql.includes('INSERT') ? 'commit сам выполняет flush, пока есть ожидающая вставка. ' : '')
        + `После фиксации B видит ${rooms(frame.reader)}. Атрибуты объекта помечены как устаревшие. Чтение в открытой A вызовет SELECT.`;
    case 'rollback':
      return frame.id === null
        ? 'Вставка не дошла до базы. Объект снова вне сессии, id остался None. Отменять в PostgreSQL нечего.'
        : 'Строка исчезла, объект вне сессии хранит id = 1. Откат не возвращает ключ в sequence PostgreSQL. Следующая вставка здесь получит 2.';
  }
}

export function bookingPlan(input: BookingInput) {
  const frames = bookingTrace(input);
  return {
    question: 'Какой список комнат прочитает B после последнего шага A?',
    options: ['[]', '[301]', '[302]'],
    answer: rooms(frames[frames.length - 1].reader),
    steps: frames.map(frame => ({
      title: frame.action === 'UPDATE' ? 'UPDATE через text()' : `session.${frame.action}(${frame.action === 'add' || frame.action === 'refresh' ? 'booking' : ''})`,
      why: explain(frame),
    })),
    tryNext: input.afterAdd === 'refresh'
      ? 'Пропусти refresh. Изменится ли результат чтения B или только поле в объекте?'
      : `Замени ${input.finish} на ${input.finish === 'commit' ? 'rollback' : 'commit'}. Какие SQL-команды уйдут в базу?`,
  };
}
