import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import { experiments } from '../app/experiments/retrieval';
import { compare, fuse, pack, quote, split } from '../app/experiments/retrieval/model';

afterEach(cleanup);

const button = (name: string | RegExp) => screen.getByRole('button', { name }) as HTMLButtonElement;
const slider = (name: string) => screen.getByRole('slider', { name }) as HTMLInputElement;
const status = () => screen.getByRole('status').textContent;
const predict = (name: string) => fireEvent.click(screen.getByRole('radio', { name }));
function open(slug: keyof typeof experiments) {
  const Experiment = experiments[slug];
  render(<Experiment />);
  expect(screen.queryByRole('radio')).toBeNull();
  fireEvent.click(button(/Эксперимент/));
  expect(button('Следующий шаг').disabled).toBe(true);
  expect(button('Выполнить').disabled).toBe(true);
  expect(status()).toBe('');
}

it('uses history first, never half of a pair, and stops on mandatory overflow', () => {
  const base = { window: 24, reserve: 8, history: 6, sources: 3 };
  expect(pack(base)).toMatchObject({ available: 5, keepHistory: false, keepSources: true, free: 2 });
  expect(pack({ ...base, history: 5 })).toMatchObject({ keepHistory: true, keepSources: false, free: 0 });
  expect(pack({ ...base, window: 28 })).toMatchObject({ keepHistory: true, keepSources: true, free: 0 });
  expect(pack({ ...base, window: 19 })).toMatchObject({ available: 0, keepHistory: false, keepSources: false });
  expect(pack({ ...base, window: 18 }).available).toBe(-1);
});

it('distinguishes omission from invalid input and invalidates a previous prediction', () => {
  open('ai02-context-window-budget');
  expect(screen.queryByText('Пропуск')).toBeNull();
  predict('Оба блока');
  fireEvent.click(button('Следующий шаг'));
  expect(status()).toContain('24 − 8 − 4 = 12');
  expect(screen.queryByText('Пропуск')).toBeNull();
  fireEvent.click(button('Выполнить'));
  expect(status()).toContain('Прогноз не совпал');
  expect(status()).toContain('Только источники');
  fireEvent.change(slider('Окно'), { target: { value: '12' } });
  expect(status()).toBe('');
  expect(button('Выполнить').disabled).toBe(true);
  predict('Ошибка бюджета');
  fireEvent.click(button('Выполнить'));
  expect(status()).toContain('Прогноз совпал');
  fireEvent.click(button('Сбросить'));
  expect(slider('Окно').value).toBe('24');
});

it('computes scale invariance, opposition and the undefined direction of zero', () => {
  const q = { x: 2, y: 0 };
  expect(compare({ q, d: { x: 6, y: 0 } })).toMatchObject({ cosine: 1, angle: 0, dot: 12 });
  expect(compare({ q, d: { x: -3, y: 0 } })).toMatchObject({ cosine: -1, angle: 180, dot: -6 });
  expect(compare({ q, d: { x: 0, y: 3 } })).toMatchObject({ cosine: 0, angle: 90, dot: 0 });
  expect(compare({ q, d: { x: 0, y: 0 } })).toMatchObject({ cosine: null, angle: null, dot: 0 });
  expect(compare({ q, d: { x: 3, y: 4 } }).angle).toBeCloseTo(53.13);
});

it('moves endpoints by keyboard, stops at the grid boundary and explains zero', () => {
  open('ai06-cosine-similarity');
  expect(screen.queryByText('90°')).toBeNull();
  predict('Ноль');
  fireEvent.click(button('Выполнить'));
  expect(screen.getByText('90°')).toBeTruthy();
  fireEvent.keyDown(button(/^Вектор q/), { key: 'ArrowDown' });
  expect(screen.getByText('q = (2, -1)')).toBeTruthy();
  expect(status()).toBe('');
  for (let i = 0; i < 5; i++) fireEvent.keyDown(button(/^Вектор d/), { key: 'ArrowUp' });
  expect(screen.getByText('d = (0, 6)')).toBeTruthy();
  fireEvent.click(button('d = (0, 0)'));
  predict('Не определён');
  fireEvent.click(button('Выполнить'));
  expect(status()).toContain('нет направления');
  expect(status()).toContain('Прогноз совпал');
});

it('captures the nearest tip when hit areas overlap and preserves both handles at exact coincidence', () => {
  open('ai06-cosine-similarity');
  fireEvent.click(button('d = (6, 0)'));
  const q = button(/^Вектор q/);
  const d = button(/^Вектор d/);
  for (let i = 0; i < 3; i++) fireEvent.keyDown(d, { key: 'ArrowLeft' });
  // A 240px plane places q at (150, 120) and d at (165, 120). The transparent
  // padding of either 40px button can receive a press on the other glyph.
  q.parentElement!.getBoundingClientRect = () => new DOMRect(0, 0, 240, 240);
  q.setPointerCapture = vi.fn();
  d.setPointerCapture = vi.fn();
  const pointer = { button: 0, pointerId: 7, clientY: 120 };
  fireEvent.pointerDown(d, { ...pointer, clientX: 150 });
  expect(q.setPointerCapture).toHaveBeenCalledWith(7);
  expect(document.activeElement).toBe(q);
  fireEvent.pointerDown(q, { ...pointer, clientX: 165 });
  expect(d.setPointerCapture).toHaveBeenCalledWith(7);
  expect(document.activeElement).toBe(d);
  fireEvent.keyDown(d, { key: 'ArrowLeft' });
  fireEvent.pointerDown(q, { ...pointer, clientX: 140 });
  fireEvent.pointerDown(d, { ...pointer, clientX: 160 });
  expect(q.setPointerCapture).toHaveBeenCalledTimes(2);
  expect(d.setPointerCapture).toHaveBeenCalledTimes(2);
});

it('slices code points, stops at the first final span and rejects zero stride', () => {
  const passage = { text: 'а🌍бв', size: 3, overlap: 2 };
  const spans = split(passage);
  expect(spans).toEqual([{ start: 0, end: 3 }, { start: 1, end: 4 }]);
  expect(quote(passage.text, spans[1])).toBe('🌍бв');
  expect(split({ ...passage, text: '' })).toHaveLength(0);
  expect(split({ ...passage, overlap: 0 })).toEqual([{ start: 0, end: 3 }, { start: 3, end: 4 }]);
  expect(() => split({ ...passage, overlap: 3 })).toThrow(RangeError);
});

it('restores only the selected quote and clears it when the source changes', () => {
  open('ai06-chunking-and-provenance');
  expect(screen.queryByRole('combobox')).toBeNull();
  predict('2');
  fireEvent.click(button('Выполнить'));
  expect(screen.getByText('В обоих [3, 5)')).toBeTruthy();
  expect(screen.getByText('source[3:8]')).toBeTruthy();
  expect(screen.getByText('« в 10»')).toBeTruthy();
  fireEvent.change(screen.getByRole('combobox'), { target: { value: '0' } });
  expect(screen.getByText('«зал в»')).toBeTruthy();
  fireEvent.change(screen.getByRole('textbox'), { target: { value: '🌍' } });
  expect(screen.queryByText('«зал в»')).toBeNull();
  fireEvent.change(slider('Размер фрагмента'), { target: { value: '1' } });
  expect(slider('Перекрытие').value).toBe('0');
  predict('1');
  fireEvent.click(button('Выполнить'));
  expect(screen.getByText('«🌍»')).toBeTruthy();
  fireEvent.click(button('Повторить'));
  expect(screen.queryByRole('combobox')).toBeNull();
  expect(slider('Размер фрагмента').value).toBe('1');
});

it('deduplicates before assigning ranks, uses zero for absence and breaks ties by ID', () => {
  const ranked = fuse({ lexical: ['A', 'A', 'B'], semantic: ['C', 'B'], k: 2 });
  expect(ranked.map(row => [row.id, row.score])).toEqual([['B', .5], ['A', 1 / 3], ['C', 1 / 3]]);
  expect(() => fuse({ lexical: [], semantic: [], k: 0 })).toThrow(RangeError);
});

it('changes contributions after reordering and changes the leader at a different K', () => {
  open('ai06-hybrid-and-rerank');
  expect(screen.queryByRole('table')).toBeNull();
  predict('B');
  fireEvent.click(button('Следующий шаг'));
  expect(screen.queryByText('0.5000')).toBeNull();
  fireEvent.click(button('Выполнить'));
  expect(screen.getByText('0.5000')).toBeTruthy();
  fireEvent.click(button(/Поднять B .*По коду/));
  predict('B');
  fireEvent.click(button('Выполнить'));
  expect(screen.getByText('0.5833')).toBeTruthy();
  fireEvent.click(button('Расширить выдачу'));
  predict('B');
  fireEvent.click(button('Выполнить'));
  expect(status()).toContain('Прогноз совпал');
  fireEvent.change(slider('K'), { target: { value: '1' } });
  predict('A');
  fireEvent.click(button('Выполнить'));
  expect(status()).toContain('Прогноз совпал');
  expect(status()).toContain('по ID');
});
