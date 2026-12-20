import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';

import { api, API_ORIGIN } from '../app/api';
import { CourseApp } from '../app/components/CourseApp';
import { MentorDialog } from '../app/components/MentorDialog';
import { summarizeCheck } from '../app/mentor';
import type { CourseData, ExecutionResult, LessonData } from '../app/types';

vi.mock('@monaco-editor/react', () => ({ loader: { config: vi.fn() }, default: ({ value, onChange, path }: {
  value: string; onChange: (value: string) => void; path: string;
}) => <textarea aria-label={path} value={value} onChange={e => onChange(e.target.value)} /> }));
vi.mock('@xterm/xterm', () => { throw new Error('Renderer unavailable'); });

const progress = { status: 'not_started' as const, theory_completed: false, task_completed: false };
const python: LessonData = {
  slug: 'references', title: 'Ссылки в Python', module_slug: 'test', module_title: 'Тестовый модуль',
  order: 1, duration: 5, xp: 20, topics: ['objects'], description: 'Учебная задача',
  has_task: true, has_solution: true, progress, workspace_kind: 'python',
  files: { 'main.py': 'items = []', 'other.py': 'UNSELECTED = 42' }, interview: [],
  markdown: '# Lesson\n\n## Теория\nTHEORY\n\n## Практика\nREFERENCE_SOLUTION',
};
const project: LessonData = { ...python, slug: 'pooling', title: 'Пул соединений', order: 2,
  has_task: false, has_solution: false, workspace_kind: 'project' };
const run: ExecutionResult = { stdout: 'RUN_OUTPUT', stderr: '', exit_code: 0, timed_out: false, duration_ms: 2 };
const checked: ExecutionResult = { ...run, passed: false, tests_passed: 1, tests_total: 3,
  exit_code: 1, stdout: 'RAW_LOG', stderr: 'TRACEBACK', tests: [{ name: 'HIDDEN', status: 'failed', passed: false }] };

const button = (name: string | RegExp) => {
  const dialog = screen.queryByRole('dialog');
  const scope = dialog && typeof name === 'string' && ['Отправить', 'Закрыть ментора', 'Очистить диалог'].includes(name)
    ? within(dialog) : screen;
  return scope.getByRole('button', { name });
};
const question = () => screen.getByLabelText('Твой вопрос') as HTMLTextAreaElement;
const setQuestion = (value: string) => fireEvent.change(question(), { target: { value } });
const ask = (value: string) => { setQuestion(value); fireEvent.click(button('Отправить')); };
const code = () => screen.getByLabelText(/^Код ·/) as HTMLInputElement;
const check = () => screen.getByLabelText(/^Последний Check/) as HTMLInputElement;

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
  window.history.replaceState({}, '', '/');
  vi.spyOn(api, 'saveFiles').mockResolvedValue({});
  vi.spyOn(api, 'openLesson').mockResolvedValue({});
  vi.spyOn(api, 'run').mockResolvedValue(run);
  vi.spyOn(api, 'check').mockResolvedValue(checked);
});
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

async function openCourse(first = python) {
  const lessons = [first, project];
  const course: CourseData = { title: 'Тест', modules: [{ slug: 'test', title: 'Тест', order: 1,
    lessons: lessons.map(lesson => ({ ...lesson, ...progress })) }],
  summary: { total: 2, completed: 0, percent: 0, xp: 0, last_opened_lesson: first.slug, theme: 'light' } };
  vi.spyOn(api, 'course').mockResolvedValue(course);
  vi.spyOn(api, 'lesson').mockImplementation(async slug => lessons.find(item => item.slug === slug)!);
  const { container } = render(<CourseApp />);
  await waitFor(() => expect(container.querySelector('.mentor-button:enabled')).toBeTruthy());
  fireEvent.click(button('AI-ментор'));
  return screen.getByRole('dialog', { name: 'AI-ментор' });
}

it('opens, runs and checks without contacting the mentor, then POSTs only a question', async () => {
  const fetch = vi.fn().mockResolvedValue(Response.json({ answer: 'Посмотри на обе ссылки.' }));
  vi.stubGlobal('fetch', fetch);
  const dialog = await openCourse();
  expect(within(dialog).getByText(/В OpenAI уйдут/)).toBeTruthy();
  expect(code().checked).toBe(false);
  expect(check().disabled).toBe(true);
  fireEvent.keyDown(question(), { ctrlKey: true, key: 'Enter' });
  expect(api.run).not.toHaveBeenCalled();
  fireEvent.click(button('Run'));
  await screen.findByText('RUN_OUTPUT');
  expect(check().disabled).toBe(true);
  fireEvent.click(button('Проверить'));
  await screen.findByText(/Последний Check · не пройден · 1\/3/);
  expect(check().checked).toBe(false);
  expect(fetch).not.toHaveBeenCalled();
  ask('Почему два имени?');
  await screen.findByText('Посмотри на обе ссылки.');
  expect(fetch).toHaveBeenCalledTimes(1);
  const [url, init] = fetch.mock.calls[0];
  expect(url).toBe(API_ORIGIN + '/api/mentor');
  expect(init.method).toBe('POST');
  expect(JSON.parse(init.body)).toEqual({ lesson_slug: python.slug, question: 'Почему два имени?', history: [] });
});

it('shares only the selected editor and verified summary, never terminal data or attachments by default', async () => {
  const mentor = vi.spyOn(api, 'mentor').mockResolvedValue({ answer: 'Что изменилось?' });
  await openCourse();
  fireEvent.click(button('Проверить'));
  await screen.findByText(/Последний Check · не пройден/);
  fireEvent.click(button('Run'));
  await screen.findByText('RUN_OUTPUT');
  fireEvent.click(code());
  fireEvent.click(screen.getAllByRole('button', { name: 'other.py' })[0]);
  expect(code().checked).toBe(false);
  fireEvent.change(screen.getByLabelText('references/other.py'), { target: { value: 'new_value = 5' } });
  fireEvent.click(code());
  fireEvent.click(check());
  ask('Первый');
  await screen.findByText('Что изменилось?');
  expect(mentor.mock.calls[0][0]).toEqual({
    lesson_slug: python.slug, question: 'Первый', history: [], code: 'new_value = 5',
    check: { status: 'failed', tests_passed: 1, tests_total: 3 },
  });
  expect(code().checked || check().checked).toBe(false);
  expect(screen.getByText(/могут ссылаться на вложения/)).toBeTruthy();
  fireEvent.click(button('Закрыть ментора'));
  fireEvent.click(button('AI-ментор'));
  ask('Второй');
  await screen.findByText('Второй');
  expect(mentor.mock.calls[1][0]).toEqual({ lesson_slug: python.slug, question: 'Второй', history: [
    { role: 'user', content: 'Первый' }, { role: 'assistant', content: 'Что изменилось?' },
  ] });
  fireEvent.click(check());
  ask('Третий');
  await screen.findByText('Третий');
  expect(mentor.mock.calls[2][0].code).toBeUndefined();
  expect(mentor.mock.calls[2][0].check).toEqual({ status: 'failed', tests_passed: 1, tests_total: 3 });
  expect(JSON.stringify(mentor.mock.calls)).not.toMatch(/RAW_LOG|TRACEBACK|HIDDEN|RUN_OUTPUT|UNSELECTED|REFERENCE_SOLUTION/);
  expect(JSON.stringify(localStorage)).not.toContain('Третий');
});

it('allows a code-only send and blocks oversized code without blocking the question', async () => {
  const mentor = vi.spyOn(api, 'mentor').mockResolvedValue({ answer: 'Ответ' });
  await openCourse();
  fireEvent.click(code());
  ask('Что здесь?');
  await screen.findByText('Ответ');
  expect(mentor.mock.calls[0][0].code).toBe('items = []');
  expect(mentor.mock.calls[0][0].check).toBeUndefined();
  fireEvent.change(screen.getByLabelText('references/main.py'), { target: { value: 'x'.repeat(6001) } });
  expect(code().disabled).toBe(true);
  ask('Без кода');
  await screen.findByText('Без кода');
  expect(mentor.mock.calls[1][0].code).toBeUndefined();
});

it('blocks double submits and aborts on navigation, ignoring even a late resolved response', async () => {
  let resolve!: (data: { answer: string }) => void;
  const pending = new Promise<{ answer: string }>(done => { resolve = done; });
  const mentor = vi.spyOn(api, 'mentor').mockReturnValueOnce(pending).mockResolvedValue({ answer: 'Новый ответ' });
  await openCourse();
  fireEvent.click(code());
  ask('Предыдущий урок');
  fireEvent.submit(question().form!);
  expect(mentor).toHaveBeenCalledTimes(1);
  expect((button('Отправить') as HTMLButtonElement).disabled).toBe(true);
  expect(screen.getByText('Ментор готовит ответ…')).toBeTruthy();
  const signal = mentor.mock.calls[0][1];
  fireEvent.click(button(/Пул соединений/));
  await screen.findByText('Практика FastAPI и PostgreSQL');
  expect(signal.aborted).toBe(true);
  expect(screen.queryByRole('dialog')).toBeNull();
  fireEvent.click(button('AI-ментор'));
  expect(code().disabled && check().disabled).toBe(true);
  expect(question().value).toBe('');
  await act(async () => resolve({ answer: 'Запоздалый ответ' }));
  expect(screen.queryByText('Запоздалый ответ')).toBeNull();
  ask('Как устроен пул?');
  await screen.findByText('Новый ответ');
  expect(mentor.mock.calls[1][0]).toEqual({ lesson_slug: 'pooling', question: 'Как устроен пул?', history: [] });
  fireEvent.keyDown(question(), { key: 'Escape' });
  expect(document.activeElement).toBe(button('AI-ментор'));
});

it('limits followups to two bounded pairs, renders plain text and clears local history', async () => {
  const answer = '<img src="/unexpected">' + 'я'.repeat(900);
  const mentor = vi.spyOn(api, 'mentor').mockResolvedValue({ answer });
  render(<MentorDialog open slug="lesson" title="Без редактора" context={{}} onClose={vi.fn()} />);
  setQuestion('  ');
  expect((button('Отправить') as HTMLButtonElement).disabled).toBe(true);
  for (const value of ['первый', 'второй', 'третий', 'четвёртый']) {
    ask(value);
    await screen.findByText(value);
  }
  expect(screen.getByRole('log').querySelector('img')).toBeNull();
  expect(mentor.mock.calls[3][0].history).toEqual(['второй', 'третий'].flatMap(content => [
    { role: 'user', content }, { role: 'assistant', content: answer.slice(0, 800) },
  ]));
  fireEvent.click(button('Очистить диалог'));
  expect(screen.queryByRole('log')).toBeNull();
  ask('Сначала');
  await screen.findByText('Сначала');
  expect(mentor.mock.calls[4][0].history).toEqual([]);
});

it('keeps the question editable on a setup error and does not treat failures as history or Check', async () => {
  vi.mocked(api.check).mockRejectedValue(new Error('Ошибка сети'));
  const mentor = vi.spyOn(api, 'mentor').mockRejectedValueOnce(new Error('AI-ментор не настроен.'))
    .mockResolvedValueOnce({ answer: 'Давай разберём.' });
  await openCourse();
  fireEvent.click(button('Проверить'));
  await screen.findByText('Ошибка сети');
  expect(check().disabled).toBe(true);
  ask('С чего начать?');
  expect((await screen.findByRole('alert')).textContent).toBe('AI-ментор не настроен.');
  expect(question().value).toBe('С чего начать?');
  expect(mentor).toHaveBeenCalledTimes(1);
  fireEvent.click(button('Отправить'));
  await screen.findByText('Давай разберём.');
  expect(mentor.mock.calls[1][0].history).toEqual([]);
});

it('never guesses a successful Check from output or inconsistent counts', () => {
  expect(summarizeCheck({ ...run, stdout: '3 passed' } as ExecutionResult)).toBeUndefined();
  expect(summarizeCheck({ passed: false, timed_out: true, tests_total: 0, tests_passed: 0 }))
    .toEqual({ status: 'timeout' });
  expect(summarizeCheck({ passed: false, tests_passed: 42, tests_total: 1 })).toEqual({ status: 'failed' });
});

it.each(['index', 'transaction'] as const)('uses the %s editor and never includes plans or the other session', async kind => {
  const tx = kind === 'transaction';
  const manifest = { lesson_id: 'lab', task_id: 'one', title: 'Упражнение', queries: ['HIDDEN_QUERY'],
    prompt: 'Учебная задача', starter_sql: 'SELECT A', starter: 'CREATE INDEX idx', scenarios: [], completed: false };
  const result = { passed: true, tests_passed: 3, tests_total: 3, completed: true, task_id: 'one',
    feedback: [{ code: 'success', message: 'PRIVATE_DETAIL', sqlstate: null }] };
  vi.stubGlobal('fetch', vi.fn(async (url: string) => Response.json(url.endsWith('/check') ? result : manifest)));
  const mentor = vi.spyOn(api, 'mentor').mockResolvedValue({ answer: 'Разберём шаги.' });
  await openCourse({ ...python, slug: 'lab', workspace_kind: kind });
  const editor = await screen.findByLabelText(tx ? 'transaction/lab/A.sql' : 'index/lab.sql');
  fireEvent.change(editor, { target: { value: 'CURRENT' } });
  fireEvent.click(button(tx ? 'Check A' : 'Check'));
  await screen.findByText(/Последний Check.*3\/3/);
  fireEvent.click(code());
  fireEvent.click(check());
  ask('Что изменилось?');
  await screen.findByText('Разберём шаги.');
  expect(mentor.mock.calls[0][0]).toEqual({ lesson_slug: 'lab', question: 'Что изменилось?', history: [],
    code: 'CURRENT', check: { status: 'passed', tests_passed: 3, tests_total: 3 } });
  if (tx) {
    fireEvent.click(code());
    fireEvent.click(check());
    const second = screen.getByLabelText('transaction/lab/B.sql');
    fireEvent.focus(second);
    fireEvent.change(second, { target: { value: 'SECOND' } });
    expect(code().checked).toBe(false);
    expect(check().disabled).toBe(true);
    fireEvent.click(code());
    ask('А в B?');
    await screen.findByText('А в B?');
    expect(mentor.mock.calls[1][0].code).toBe('SECOND');
    expect(mentor.mock.calls[1][0].check).toBeUndefined();
  }
});
