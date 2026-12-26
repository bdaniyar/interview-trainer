import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, describe, expect, it } from 'vitest';
import { experiments } from '../app/experiments/backend';
import { joinFilter, joinPlan, joinRows, type JoinInput } from '../app/experiments/backend/join';
import { bookingPlan, bookingTrace, type BookingInput } from '../app/experiments/backend/booking';
import { retryPlan, retryTrace, type RetryInput } from '../app/experiments/backend/retry';
import type { Plan } from '../app/experiments/Experiment';
import traces from './backendExperiments.json';

function checkPlan(plan: Plan, expected: string) {
  expect(new Set(plan.options).size).toBe(plan.options.length);
  expect(plan.options).toContain(expected);
  expect(plan.answer).toBe(expected);
}

describe('PostgreSQL 17 and Python traces from scripts/verify_backend_experiments.py', () => {
  it('matches every shop-v1 result in order, including repeated keys and real null values', () => {
    expect(traces.join).toHaveLength(18);
    for (const item of traces.join) {
      const input = item.input as JoinInput;
      expect(joinFilter(input)).toBe(item.clause);
      const result = joinRows(input).map(row => [row.user, row.order, row.status]);
      expect(result).toEqual(item.rows);
      const absent = item.rows.filter(row => row[1] === null);
      checkPlan(joinPlan(input), `Всего ${item.rows.length} · с NULL ${absent.length}`);
    }
  });

  it('does not invent NULL replacements after filtering an existing order in WHERE', () => {
    const input: JoinInput = { placement: 'or', status: 'paid', extra: true };
    expect(joinRows(input, 1)).toHaveLength(5);
    expect(joinRows(input, 2).some(row => row.order === 14)).toBe(true);
    expect(joinRows(input).map(row => row.user)).toEqual([1, 2, 2, 3, 5]);
  });

  it('matches SQLAlchemy events, loaded attributes and separate reads on PostgreSQL and SQLite', () => {
    expect(traces.booking).toHaveLength(8);
    for (const item of traces.booking) {
      const input = item.input as BookingInput;
      expect(bookingTrace(input)).toEqual(item.frames);
      const reader = item.frames[item.frames.length - 1].reader;
      checkPlan(bookingPlan(input), reader === null ? '[]' : `[${reader}]`);
    }
  });

  it('matches real POST /jobs responses, committed jobs and worker effects', () => {
    expect(traces.retry).toHaveLength(8);
    for (const item of traces.retry) {
      const input = item.input as RetryInput;
      expect(retryTrace(input)).toEqual(item.result);
      const label = item.result.jobs.length === 1 ? '1 строка' : '2 строки';
      checkPlan(retryPlan(input), `${item.result.attempts[1].status} · ${label}`);
    }
  });
});

afterEach(cleanup);
const button = (name: string | RegExp) => screen.getByRole('button', { name });
const field = (name: string) => screen.getByRole('combobox', { name });
const choose = (name: string, value: string) => fireEvent.change(field(name), { target: { value } });
const predict = (name: string) => fireEvent.click(screen.getByRole('radio', { name }));
const next = () => fireEvent.click(button('Следующий шаг'));
const execute = () => fireEvent.click(button('Выполнить'));
const report = () => screen.getByRole('status').textContent;

function open(slug: keyof typeof experiments) {
  const View = experiments[slug];
  render(<View />);
  expect(screen.queryByRole('radio')).toBeNull();
  fireEvent.click(button(/Эксперимент/));
  expect(report()).toBe('');
  expect((button('Следующий шаг') as HTMLButtonElement).disabled).toBe(true);
  expect((button('Выполнить') as HTMLButtonElement).disabled).toBe(true);
}

it('reveals the intermediate NULL row before WHERE and removes it only on the final step', () => {
  open('s10-left-join');
  expect(within(screen.getByRole('table', { name: 'users' })).getAllByRole('row')).toHaveLength(5);
  expect(within(screen.getByRole('table', { name: 'orders' })).getAllByRole('row')).toHaveLength(6);
  expect(screen.queryByRole('table', { name: 'Строки результата' })).toBeNull();
  choose('Где фильтровать', 'where');
  fireEvent.click(button(/Добавить покупателя/));
  expect(screen.getByRole('cell', { name: '5' })).toBeTruthy();
  predict('Всего 6 · с NULL 3');
  next();
  expect(screen.queryByRole('cell', { name: 'NULL' })).toBeNull();
  next();
  expect(screen.getAllByRole('cell', { name: 'NULL' })).toHaveLength(4);
  expect(report()).not.toContain('Прогноз');
  next();
  expect(report()).toContain('Прогноз не совпал');
  expect(report()).toContain('UNKNOWN');
  expect(screen.queryByRole('cell', { name: 'NULL' })).toBeNull();
  expect(within(screen.getByRole('table', { name: 'Строки результата' })).getAllByRole('row')).toHaveLength(4);

  choose('Статус заказа', 'new');
  expect(report()).toBe('');
  expect(screen.queryByRole('radio', { checked: true })).toBeNull();
  predict('Всего 1 · с NULL 0');
  execute();
  expect(report()).toContain('Прогноз совпал');
  expect(screen.getByRole('cell', { name: '14' })).toBeTruthy();
  fireEvent.click(button('Сбросить'));
  expect(field('Где фильтровать')).toMatchObject({ value: 'on' });
  expect(field('Статус заказа')).toMatchObject({ value: 'paid' });
  expect(button(/Добавить покупателя/).getAttribute('aria-pressed')).toBe('false');
});

it('tracks stale ORM fields through refresh and rollback without disclosing a result at the start', () => {
  open('s16-add-flush-commit-and-refresh');
  expect(screen.queryByRole('table')).toBeNull();
  choose('Завершение в A', 'rollback');
  predict('[302]');
  next();
  const current = () => within(screen.getAllByRole('row').at(-1)!);
  const cells = () => current().getAllByRole('cell').map(cell => cell.textContent);
  expect(current().getByText('None · 301')).toBeTruthy();
  next();
  expect(current().getByText('INSERT')).toBeTruthy();
  expect(current().getByText('1 · 301')).toBeTruthy();
  next();
  expect(cells()).toEqual(['1 · 301', '302', '[]']);
  next();
  expect(current().getByText('SELECT')).toBeTruthy();
  expect(cells()).toEqual(['1 · 302', '302', '[]']);
  next();
  expect(cells()).toEqual(['1 · 302', 'нет', '[]']);
  expect(report()).toContain('Следующая вставка здесь получит 2');
  expect(report()).toContain('Прогноз не совпал');
  fireEvent.click(button('Повторить'));
  expect(field('Завершение в A')).toMatchObject({ value: 'rollback' });
  expect(screen.queryByRole('table')).toBeNull();
  fireEvent.click(button('Сбросить'));
  expect(field('Завершение в A')).toMatchObject({ value: 'commit' });
  choose('После add', 'none');
  predict('[301]');
  execute();
  expect(current().getByText('INSERT')).toBeTruthy();
  expect(current().getByText('COMMIT')).toBeTruthy();
  expect(current().getByText('expired')).toBeTruthy();
  expect(report()).toContain('Прогноз совпал');
});

it('distinguishes committed work from a lost reply, replay, conflicting data and a new key', () => {
  open('s20-idempotency');
  const ledger = () => within(screen.getByRole('group', { name: 'Записи в базе' }));
  expect(ledger().getByText('jobs · 0')).toBeTruthy();
  expect(screen.queryByText(/J1/)).toBeNull();
  predict('201 · 2 строки');
  next();
  expect(ledger().getByText('jobs · 1')).toBeTruthy();
  expect(screen.getByText('ждёт')).toBeTruthy();
  next();
  expect(screen.getByText('ответ потерян')).toBeTruthy();
  next();
  expect(screen.getByText('200 · J1')).toBeTruthy();
  expect(ledger().getByText('effects · 0')).toBeTruthy();
  next();
  expect(ledger().getByText('Сумма 30')).toBeTruthy();
  expect(report()).toContain('Прогноз не совпал');
  expect(report()).toContain('exactly-once');
  choose('n при повторе', '5');
  predict('409 · 1 строка');
  execute();
  expect(report()).toContain('Прогноз совпал');
  expect(ledger().getByText('jobs · 1')).toBeTruthy();
  choose('Ключ повтора', 'k5');
  fireEvent.click(button('Потерять первый ответ'));
  predict('201 · 2 строки');
  execute();
  expect(screen.queryByText('ответ потерян')).toBeNull();
  expect(ledger().getByText('jobs · 2')).toBeTruthy();
  expect(ledger().getByText('Сумма 55')).toBeTruthy();
  fireEvent.click(button('Сбросить'));
  expect(field('Ключ повтора')).toMatchObject({ value: 'k4' });
  expect(field('n при повторе')).toMatchObject({ value: '4' });
  expect(button('Потерять первый ответ').getAttribute('aria-pressed')).toBe('true');
});
