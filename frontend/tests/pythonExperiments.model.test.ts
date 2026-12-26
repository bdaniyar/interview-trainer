import { describe, expect, it } from 'vitest';
import {
  callState, copyPlan, copyState, defaultPlan, gatherPlan, list, seconds, timeline,
} from '../app/experiments/python/model';

describe('Python list references', () => {
  it.each(['alias', 'shallow', 'deep'] as const)('preserves identity under %s for each target', binding => {
    for (const first of ['outer', 'inner'] as const) {
      for (const second of ['outer', 'inner', 'skip'] as const) {
        const input = { binding, first, second };
        const plan = copyPlan(input);
        const { a, b } = copyState(input, plan.steps.length);
        const expected = [[1, 2], 3] as [number[], ...number[]];
        const targets = second === 'skip' ? [first] : [first, second];
        targets.forEach((target, i) => {
          if (target === 'outer') expected.push(4 + i);
          else expected[0].push(4 + i);
        });
        expect(b).toEqual(expected);
        expect(a === b).toBe(binding === 'alias');
        expect(a[0] === b![0]).toBe(binding !== 'deep');
        if (binding === 'shallow') expect(a).toEqual([expected[0], 3]);
        if (binding === 'deep') expect(a).toEqual([[1, 2], 3]);
        expect(plan.answer).toBe(list(a));
        expect(plan.options).toContain(plan.answer);
        expect(plan.options.length).toBeGreaterThan(1);
        expect(copyState(input, 0)).toEqual({ a: [[1, 2], 3], b: null });
        expect(copyState(input, 1).b).toEqual([[1, 2], 3]);
      }
    }
  });
});

describe('Python function defaults', () => {
  it.each(['[]', 'None'] as const)('separates printed values from live references with %s', bucket => {
    for (const calls of [2, 3, 4]) {
      for (const explicit of [true, false]) {
        const input = { calls, explicit, bucket };
        const plan = defaultPlan(input);
        const { records, objects } = callState(input, plan.steps.length);
        const expected = Array.from({ length: calls }, (_, i) => i + 1)
          .filter(x => x === 1 || (bucket === '[]' && !(explicit && x === 2)));
        expect(records[0].printed).toEqual([1]);
        expect(records[0].current).toEqual(expected);
        expect(records[0].current === records[1].current).toBe(bucket === '[]' && !explicit);
        expect(objects).toHaveLength(bucket === 'None' ? calls : explicit ? 2 : 1);
        expect(plan.answer).toBe(list(expected));
        expect(plan.options).toContain(plan.answer);
        expect(callState(input, 1).objects).toEqual(bucket === 'None' ? [] : [[]]);
        expect(callState(input, 2).records[0].current).toEqual([1]);
      }
    }
  });
});

describe('asyncio.gather', () => {
  it('separates completion order, tied waits and argument order', () => {
    const trace = timeline({ A: 10, B: 1, C: 1 });
    expect(trace.events.map(e => e.time)).toEqual([0, 1, 10, 11, 12]);
    expect(trace.events.filter(e => e.done.length).map(e => e.done)).toEqual([['B', 'C'], ['A']]);
    expect(trace.results).toEqual(['A', 'B', 'C']);
  });

  it('compares wait intervals for every supported duration triple, including ties', () => {
    for (let A = 1; A <= 10; A++) for (let B = 1; B <= 10; B++) for (let C = 1; C <= 10; C++) {
      const input = { A, B, C };
      const plan = gatherPlan(input);
      const trace = timeline(input);
      expect(trace.sequential.map(({ start, end }) => [start, end])).toEqual([[0, A], [A, A + B], [A + B, A + B + C]]);
      expect(trace.concurrent.map(({ start, end }) => [start, end])).toEqual([[0, A], [0, B], [0, C]]);
      expect(trace.events.at(-1)?.time).toBe(A + B + C);
      expect(plan.answer).toBe(seconds(Math.max(A, B, C)));
      expect(plan.options).toContain(plan.answer);
      expect(new Set(plan.options).size).toBe(plan.options.length);
      expect(plan.steps.every(step => step.why.length > 0)).toBe(true);
    }
  });
});
