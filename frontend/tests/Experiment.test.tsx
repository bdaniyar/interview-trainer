import { afterEach, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { Experiment } from '../app/experiments/Experiment';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

function Counter() {
  return <Experiment title="Тест шагов" initial={1}
    controls={(n, change) => <button onClick={() => change(n + 1)}>Число {n}</button>}
    scene={(n, step) => <span>Значение {n + step}</span>}
    plan={n => ({
      question: 'Что получится через два шага?',
      options: [String(n + 1), String(n + 2)],
      answer: String(n + 2),
      steps: [{ title: 'Сложение', why: 'Прибавили один.' }, { title: 'Готово', why: 'Прибавили ещё один.' }],
      tryNext: 'Что будет с большим числом?',
    })} />;
}

const button = (name: string | RegExp) => screen.getByRole('button', { name }) as HTMLButtonElement;
const click = (name: string | RegExp) => fireEvent.click(button(name));
const predict = (name: string) => fireEvent.click(screen.getByRole('radio', { name }));

it('gates every path to the outcome, accepts a wrong forecast and keeps explanations until the step', () => {
  const fetchSpy = vi.spyOn(globalThis, 'fetch').mockRejectedValue(new Error('Offline'));
  render(<Counter />);
  expect(screen.queryByRole('radio')).toBeNull();
  click(/Эксперимент/);
  expect(screen.getByText('Значение 1')).toBeTruthy();
  expect(button('Следующий шаг').disabled).toBe(true);
  expect(button('Выполнить').disabled).toBe(true);
  expect(screen.queryByText('Прибавили один.')).toBeNull();
  predict('2');
  click('Следующий шаг');
  expect(screen.getByText('Значение 2')).toBeTruthy();
  expect(screen.getByText('Прибавили один.')).toBeTruthy();
  expect(screen.queryByText('Прибавили ещё один.')).toBeNull();
  expect(screen.queryByText(/Прогноз не совпал/)).toBeNull();
  click('Следующий шаг');
  expect(screen.getByText('Значение 3')).toBeTruthy();
  expect(screen.getByText('Прогноз не совпал')).toBeTruthy();
  expect(screen.getByText('Результат — 3.')).toBeTruthy();
  expect(screen.getByText('Проверь себя')).toBeTruthy();
  click('Повторить');
  predict('3');
  click('Выполнить');
  expect(screen.getByText('Прогноз совпал')).toBeTruthy();
  expect(document.activeElement).toBe(screen.getByRole('status'));
  expect(fetchSpy).not.toHaveBeenCalled();
});

it('restarts the forecast when inputs change and restores the original data on reset', () => {
  render(<Counter />);
  click(/Эксперимент/);
  predict('2');
  click('Следующий шаг');
  click('Число 1');
  expect(button('Следующий шаг').disabled).toBe(true);
  expect(screen.queryByText('Прибавили один.')).toBeNull();
  predict('4');
  click('Выполнить');
  click('Повторить');
  expect(button('Число 2')).toBeTruthy();
  click('Сбросить');
  expect(button('Число 1')).toBeTruthy();
  expect(button('Выполнить').disabled).toBe(true);
  expect(screen.queryByText('Прогноз совпал')).toBeNull();
});

