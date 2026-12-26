import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, expect, it } from 'vitest';
import { experiments } from '../app/experiments/python';

afterEach(cleanup);

function button(name: string | RegExp) {
  return screen.getByRole<HTMLButtonElement>('button', { name });
}

function open(slug: keyof typeof experiments) {
  const Lab = experiments[slug];
  render(<Lab />);
  expect(screen.queryByRole('radio')).toBeNull();
  fireEvent.click(button(/Эксперимент/));
  expect(button('Выполнить').disabled).toBe(true);
  expect(button('Следующий шаг').disabled).toBe(true);
  expect(screen.getByRole('status').textContent).toBe('');
}

function predict(name: string) {
  fireEvent.click(screen.getByRole('radio', { name }));
}

function choose(label: string, value: string) {
  fireEvent.change(screen.getByRole('combobox', { name: label }), { target: { value } });
}

const next = () => fireEvent.click(button('Следующий шаг'));
const run = () => fireEvent.click(button('Выполнить'));
const status = () => screen.getByRole('status').textContent;

it('reveals identity before mutation, then changes exactly one shared object per append', () => {
  open('copying');
  expect(screen.getByRole('img').getAttribute('aria-label')).toContain('Имя b ещё не задано');
  expect(screen.queryByText(/a is b/)).toBeNull();
  predict('[[1, 2], 3]');
  next();
  expect(screen.getByText('a is b → False')).toBeTruthy();
  expect(screen.getByText('a[0] is b[0] → True')).toBeTruthy();
  expect(screen.queryByText('Теперь')).toBeNull();
  next();
  expect(screen.getByText('b = [[1, 2], 3, 4]')).toBeTruthy();
  expect(screen.queryByText('a = [[1, 2, 5], 3]')).toBeNull();
  next();
  expect(status()).toContain('Прогноз не совпал');
  expect(screen.getByText('a = [[1, 2, 5], 3]')).toBeTruthy();
  expect(screen.getByText('b = [[1, 2, 5], 3, 4]')).toBeTruthy();
  choose('Связать b', 'deep');
  expect(status()).toBe('');
  expect(button('Выполнить').disabled).toBe(true);
  choose('Изменить список', 'inner');
  choose('Ещё один append', 'skip');
  predict('[[1, 2], 3]');
  run();
  expect(status()).toContain('Прогноз совпал');
  expect(screen.getByRole('img', { name: /Вложенные списки разные/ })).toBeTruthy();
  expect(screen.getByText('b = [[1, 2, 4], 3]')).toBeTruthy();
  choose('Связать b', 'alias');
  predict('[[1, 2, 4], 3]');
  run();
  expect(screen.getByRole('img', { name: /Внешний список общий/ })).toBeTruthy();
  fireEvent.click(button('Сбросить'));
  expect(screen.getByDisplayValue('b = a.copy()')).toBeTruthy();
  expect(screen.getByDisplayValue('b[0].append(5)')).toBeTruthy();
  expect(status()).toBe('');
});

it('shows what was returned and what the first call sees now, including explicit []', () => {
  open('mutable-default-arguments');
  const table = within(screen.getByRole('table'));
  expect(table.queryByText('№1')).toBeNull();
  predict('[1]');
  next();
  expect(status()).toContain('Выполняется def');
  expect(table.queryByText('№1')).toBeNull();
  next();
  expect(table.getByText('№1')).toBeTruthy();
  expect(table.queryByText('[1, 2]')).toBeNull();
  run();
  expect(table.getAllByText('№1')).toHaveLength(3);
  expect(table.getByText('[1]')).toBeTruthy();
  expect(screen.getByText('a is b → True')).toBeTruthy();
  expect(status()).toContain('Прогноз не совпал');
  fireEvent.click(screen.getByRole('checkbox'));
  choose('Вызовы', '4');
  predict('[1, 3, 4]');
  run();
  expect(table.getByText('b = add(2, [])')).toBeTruthy();
  expect(table.getByText('№2')).toBeTruthy();
  expect(status()).toContain('Прогноз совпал');
  choose('Значение bucket', 'None');
  expect(screen.getByText(/if bucket is None/)).toBeTruthy();
  predict('[1]');
  run();
  expect(table.getByText('№4')).toBeTruthy();
  expect(table.getByText('[4]')).toBeTruthy();
  expect(screen.getByText('a is b → False')).toBeTruthy();
  expect(status()).toContain('Прогноз совпал');
  fireEvent.click(button('Сбросить'));
  expect(screen.getByDisplayValue('[]')).toBeTruthy();
  expect(screen.getByDisplayValue('3')).toBeTruthy();
  expect(screen.getByRole<HTMLInputElement>('checkbox').checked).toBe(false);
});

it('plots only elapsed intervals and groups ties without changing gather results', () => {
  open('gather');
  const result = "['A', 'B', 'C']";
  expect(screen.queryByText(result)).toBeNull();
  expect(screen.queryByText(/Финиш в gather/)).toBeNull();
  predict('0,9 с');
  next();
  expect(screen.getAllByRole('img', { name: /ещё не запущена/ })).toHaveLength(2);
  expect(screen.getAllByRole('img', { name: /ожидание/ })).toHaveLength(4);
  next();
  expect(screen.getByRole('img', { name: /B · Остаток, завершена/ })).toBeTruthy();
  expect(screen.queryByText(result)).toBeNull();
  run();
  expect(status()).toContain('Прогноз не совпал');
  expect(screen.getByText('B → C → A')).toBeTruthy();
  expect(screen.getByText(result)).toBeTruthy();
  expect(screen.getByText('≈ 0,9 с')).toBeTruthy();
  expect(screen.getByText('≈ 0,4 с')).toBeTruthy();
  const sliders = screen.getAllByRole('slider');
  for (const slider of sliders) fireEvent.change(slider, { target: { value: '10' } });
  expect(screen.queryByText(result)).toBeNull();
  expect(button('Следующий шаг').disabled).toBe(true);
  predict('1,0 с');
  run();
  expect(status()).toContain('Прогноз совпал');
  expect(screen.getByText('A + B + C')).toBeTruthy();
  expect(screen.getByText(/не гарантирован/)).toBeTruthy();
  expect(screen.getByText(result)).toBeTruthy();
  fireEvent.click(button('Повторить'));
  expect(sliders.every(s => s.getAttribute('aria-valuetext') === '1,0 с')).toBe(true);
  expect(button('Выполнить').disabled).toBe(true);
  fireEvent.click(button('Сбросить'));
  expect(sliders.map(s => s.getAttribute('aria-valuetext'))).toEqual(['0,4 с', '0,2 с', '0,3 с']);
});
