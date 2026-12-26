import { afterEach, expect, it } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { Checkpoints } from '../app/experiments/workflow/Checkpoints';
import { Rag } from '../app/experiments/workflow/Rag';
import { checkpointTrace, initialRestart, restartPlan, sources, stops, type Restart } from '../app/experiments/workflow/checkpoint';
import { initialSearch, search, searchModes, type Search } from '../app/experiments/workflow/rag';

afterEach(cleanup);

it('charges only complete UTF-8 excerpts and cites a fact only when admitted', () => {
  for (const mode of Object.keys(searchModes) as Search['mode'][]) {
    for (const k of [1, 2, 3]) {
      for (let budget = 0; budget <= 16; budget++) {
        const { index, hits, remaining, context, reply } = search({ mode, k, budget });
        expect(hits.every(row => row.allowed)).toBe(true);
        expect(hits.length).toBeLessThanOrEqual(k);
        expect(remaining).toBeGreaterThanOrEqual(0);
        expect(context.reduce((sum, row) => sum + row.size, remaining)).toBe(budget);
        const admitted = (mode === 'hit' && budget >= 5)
          || (mode === 'noisy' && k >= 2 && budget >= 5 && (budget < 8 || budget >= 13));
        expect(reply).toEqual(admitted ? '18:00 [b]' : null);
        if (mode === 'denied' || mode === 'missing') {
          expect(index.some(row => row.text === '18:00')).toBe(false);
          expect(hits.map(row => row.id)).toEqual(['a', 'c'].slice(0, k));
        }
      }
    }
  }
  expect(search(initialSearch).decisions.map(row => row.size)).toEqual([5, 8]);
});

it('loses uncommitted work, keeps separate snapshots and never guesses next from chat', () => {
  for (const stop of Object.keys(stops) as Restart['stop'][]) {
    for (const source of Object.keys(sources) as Restart['source'][]) {
      const trace = checkpointTrace({ stop, source });
      const crash = trace.find(frame => frame.process === null)!;
      expect(crash.live).toBeNull();
      expect(crash.saved.T.fact).toBe(stop === 'early' ? undefined : 'D3');
      const last = trace[trace.length - 1];
      const tNext = { early: 'retrieve', saved: 'draft', drafted: 'show', done: null }[stop];
      expect(crash.saved.T.next).toBe(tNext);
      expect(last.resumed).toBe(source === 'T' ? tNext : source === 'U' ? 'show' : null);
      expect(last.reads).toBe(source === 'T' && stop === 'early' ? 2 : 1);
      if (source !== 'T') expect(last.saved.T).toEqual(crash.saved.T);
      if (source !== 'U') expect(last.saved.U).toEqual(crash.saved.U);
      if (source === 'T' || source === 'U') {
        expect(last.live).toEqual({ thread: source, next: null,
          fact: source === 'T' ? 'D3' : 'D8', draft: source === 'T' ? 'День 3' : 'День 8' });
      } else {
        expect(last.live).toBeNull();
      }
    }
  }
  expect(restartPlan(initialRestart).answer).toBe('draft');
});

const click = (name: string | RegExp) => fireEvent.click(screen.getByRole('button', { name }));
const select = (name: RegExp, value: string) => fireEvent.change(screen.getByLabelText(name), { target: { value } });

it('reveals a citation only after context and clears it when permission changes', () => {
  const { container } = render(<Rag />);
  click(/Эксперимент/);
  fireEvent.click(screen.getByRole('radio', { name: /Факт не вошёл/ }));
  click('Следующий шаг');
  expect(container.querySelector('.wf-context')).toBeNull();
  click('Следующий шаг');
  expect(screen.queryByText('18:00 [b]')).toBeNull();
  click('Выполнить');
  expect(screen.getByText('18:00 [b]')).toBeTruthy();
  expect(screen.getByText('Прогноз не совпал')).toBeTruthy();
  select(/Условия поиска/, 'denied');
  expect(container.textContent).not.toContain('18:00');
  fireEvent.click(screen.getByRole('radio', { name: /Нужного факта/ }));
  click('Выполнить');
  expect(screen.getByText('Прогноз совпал')).toBeTruthy();
  expect(screen.getByText('Вызовов локального шаблона — 0')).toBeTruthy();
  click('Сбросить');
  expect(screen.getByText('18:00')).toBeTruthy();
  expect(container.querySelector('.wf-outcome')).toBeNull();
});

it('can stop between nodes, restore a saved thread or independently complete U', () => {
  const { container } = render(<Checkpoints />);
  click(/Эксперимент/);
  fireEvent.click(screen.getByRole('radio', { name: 'retrieve' }));
  for (let i = 0; i < 3; i++) click('Следующий шаг');
  expect(screen.getByText('Нет состояния')).toBeTruthy();
  expect(container.querySelector('.wf-storage')?.textContent).toContain('D3');
  click('Следующий шаг');
  expect(container.querySelector('[aria-current=step] code')?.textContent).toBe('draft');
  click('Выполнить');
  expect(screen.getByText('Прогноз не совпал')).toBeTruthy();
  select(/Второй процесс/, 'U');
  fireEvent.click(screen.getByRole('radio', { name: 'show' }));
  click('Выполнить');
  expect(screen.getByText('Прогноз совпал')).toBeTruthy();
  expect(container.querySelector('.wf-chat')?.textContent).toContain('Когда выезд? → День 8');
  click('Сбросить');
  expect(container.querySelector('.wf-chat')?.textContent).toContain('Когда заезд?');
});
