import { describe, expect, it } from 'vitest';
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
