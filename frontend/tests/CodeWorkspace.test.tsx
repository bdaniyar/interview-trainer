import { useState } from 'react';
import { afterEach, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { api } from '../app/api';
import { CodeWorkspace } from '../app/components/CodeWorkspace';

vi.mock('@monaco-editor/react', () => ({ loader: { config: vi.fn() }, default: () => null }));
// Simulate unavailable terminal renderer. The command field and text result
// must still work, including when the renderer could not load.
vi.mock('@xterm/xterm', () => { throw new Error('Renderer unavailable'); });

afterEach(() => { cleanup(); vi.restoreAllMocks(); });

const files = { 'main.py': 'print("учебный запуск")' };
const slug = 'ai07-langchain-models-messages';
function workspace() {
  render(<CodeWorkspace lessonSlug={slug} hasTask hasSolution={false} files={files}
    theme="dark" onFilesChange={vi.fn()} onSaved={vi.fn().mockResolvedValue(undefined)}
    onCheckComplete={vi.fn()} />);
}
function submit(command: string) {
  fireEvent.change(screen.getByRole('textbox', { name: 'Команда Python-терминала' }), { target: { value: command } });
  fireEvent.click(screen.getByRole('button', { name: 'Выполнить' }));
}

it('opens a runnable copy without replacing any draft files or duplicating the example', async () => {
  const draft = { 'main.py': '# старая заготовка', 'example.py': '# мои заметки', 'notes.py': '# 123' };
  const example = 'print(42)';
  const run = vi.spyOn(api, 'run').mockResolvedValue({
    stdout: '42\n', stderr: '', exit_code: 0, timed_out: false, duration_ms: 8,
  });
  const changed = vi.fn();
  function Lesson() {
    const [workingFiles, setFiles] = useState<Record<string, string>>(draft);
    return <CodeWorkspace lessonSlug="pytest" hasTask={false} hasSolution={false} files={workingFiles}
      exampleCode={example} theme="dark" onFilesChange={next => { changed(next); setFiles(next); }}
      onSaved={async () => {}} onCheckComplete={vi.fn()} />;
  }
  render(<Lesson />);
  expect(changed).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole('button', { name: 'Открыть пример' }));
  const expected = { ...draft, 'example_2.py': example };
  expect(changed).toHaveBeenCalledWith(expected);
  fireEvent.click(screen.getByRole('button', { name: 'Run' }));
  await screen.findByText('42');
  expect(run).toHaveBeenCalledWith('pytest', expected, 'example_2.py');
  fireEvent.click(screen.getAllByRole('button', { name: 'main.py' })[0]);
  fireEvent.click(screen.getByRole('button', { name: 'Открыть пример' }));
  expect(changed).toHaveBeenCalledTimes(1);
  expect(screen.queryByRole('button', { name: 'Открыть пример' })).toBeNull();
});

it('executes the current lesson files and exposes the result without xterm', async () => {
  const terminal = vi.spyOn(api, 'terminal').mockResolvedValue({
    stdout: 'учебный запуск\n', stderr: '', exit_code: 0, timed_out: false, duration_ms: 8,
  });
  workspace();
  submit('  python main.py  ');
  await screen.findByText('учебный запуск');
  expect(terminal).toHaveBeenCalledWith(slug, files, 'python main.py');
  expect(screen.getByText('exit 0')).toBeTruthy();
  submit('clear');
  expect(screen.queryByText('учебный запуск')).toBeNull();
  expect(terminal).toHaveBeenCalledTimes(1);
});

it('shows errors, prevents overlapping execution, and accepts the next command', async () => {
  let reject!: (error: Error) => void;
  const current = new Promise<never>((_, fail) => { reject = fail; });
  const terminal = vi.spyOn(api, 'terminal').mockReturnValueOnce(current).mockResolvedValueOnce({
    stdout: '/workspace\n', stderr: '', exit_code: 0, timed_out: false, duration_ms: 0,
  });
  const run = vi.spyOn(api, 'run');
  workspace();
  submit('unsupported');
  expect((screen.getByRole('button', { name: 'Выполняется…' }) as HTMLButtonElement).disabled).toBe(true);
  fireEvent.keyDown(window, { ctrlKey: true, key: 'Enter' });
  expect(run).not.toHaveBeenCalled();
  reject(new Error('Команда недоступна'));
  await screen.findByText('Команда недоступна');
  expect(screen.getByText('exit 1')).toBeTruthy();
  submit('pwd');
  await waitFor(() => expect(screen.getByText('/workspace')).toBeTruthy());
  expect(terminal).toHaveBeenLastCalledWith(slug, files, 'pwd');
});

const starterCode = 'def task():\n    raise NotImplementedError\n';
const exampleCode = 'print("пример")\n';

function renderRecovery(initial: Record<string, string>, hasTask = true) {
  const changed = vi.fn();
  function Lesson() {
    const [current, setFiles] = useState(initial);
    return <CodeWorkspace lessonSlug="s14-lifespan" hasTask={hasTask} hasSolution files={current}
      exampleCode={exampleCode} starterCode={starterCode} theme="light"
      onFilesChange={next => { changed(next); setFiles(next); }} onSaved={async () => {}}
      onCheckComplete={vi.fn()} />;
  }
  render(<Lesson />);
  return changed;
}

const restore = { name: 'Вернуть заготовку' };

it('only replaces main.py after confirmation, preserves collisions and runs the restored file', async () => {
  const initial = {
    'main.py': '# старая заметка\n', 'draft.py': '# один', 'draft_2.py': '',
    'notes.py': '# мой файл', 'example.py': exampleCode,
  };
  const run = vi.spyOn(api, 'run').mockResolvedValue({
    stdout: 'готово\n', stderr: '', exit_code: 0, timed_out: false, duration_ms: 8,
  });
  const confirm = vi.spyOn(window, 'confirm').mockReturnValueOnce(false).mockReturnValueOnce(true);
  const changed = renderRecovery(initial);
  expect(changed).not.toHaveBeenCalled();
  expect(confirm).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole('button', { name: 'Открыть пример' }));
  fireEvent.click(screen.getByRole('button', restore));
  expect(confirm).toHaveBeenCalledWith(expect.stringContaining('draft_3.py'));
  expect(changed).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole('button', restore));
  const recovered = { ...initial, 'draft_3.py': initial['main.py'], 'main.py': starterCode };
  expect(changed).toHaveBeenCalledTimes(1);
  expect(changed).toHaveBeenCalledWith(recovered);
  expect(screen.queryByRole('button', restore)).toBeNull();
  expect(run).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole('button', { name: 'Run' }));
  await screen.findByText('готово');
  expect(run).toHaveBeenCalledWith('s14-lifespan', recovered, 'main.py');
});

it('backs up even an empty main.py and leaves renamed files in place', () => {
  vi.spyOn(window, 'confirm').mockReturnValue(true);
  const changed = renderRecovery({ 'main.py': '', 'renamed.py': '# notes' });
  fireEvent.click(screen.getByRole('button', restore));
  expect(changed).toHaveBeenCalledWith({ 'main.py': starterCode, 'draft.py': '', 'renamed.py': '# notes' });
});

it('can restore a missing main.py without inventing an empty backup', () => {
  const confirm = vi.spyOn(window, 'confirm').mockReturnValue(true);
  const changed = renderRecovery({ 'renamed.py': '# notes' });
  fireEvent.click(screen.getByRole('button', restore));
  expect(confirm).toHaveBeenCalledWith(expect.stringContaining('Создать main.py'));
  expect(changed).toHaveBeenCalledWith({ 'main.py': starterCode, 'renamed.py': '# notes' });
});

it('does not offer a redundant starter or recovery for ungraded lessons', () => {
  renderRecovery({ 'main.py': starterCode });
  expect(screen.queryByRole('button', restore)).toBeNull();
  cleanup();
  renderRecovery({ 'main.py': '# заметка' }, false);
  expect(screen.queryByRole('button', restore)).toBeNull();
});

it.each([
  [24, ''],
  [5, 'я'.repeat(50_000)],
] as const)('keeps a full workspace of %i files intact', (count, body) => {
  const initial = Object.fromEntries(Array.from({ length: count }, (_, i) => [i ? i + '.py' : 'main.py', body]));
  const alert = vi.spyOn(window, 'alert').mockImplementation(() => {});
  const changed = renderRecovery(initial);
  fireEvent.click(screen.getByRole('button', restore));
  expect(alert).toHaveBeenCalledWith(expect.stringContaining('Файлы остались без изменений'));
  expect(changed).not.toHaveBeenCalled();
});

it('ignores execution and save shortcuts from the offline experiment', () => {
  const onSaved = vi.fn().mockResolvedValue(undefined);
  const run = vi.spyOn(api, 'run');
  const check = vi.spyOn(api, 'check');
  render(<>
    <section className="experiment"><input aria-label="Параметр" /></section>
    <CodeWorkspace lessonSlug={slug} hasTask hasSolution={false} files={files}
      theme="dark" onFilesChange={vi.fn()} onSaved={onSaved} onCheckComplete={vi.fn()} />
  </>);
  const field = screen.getByLabelText('Параметр');
  fireEvent.keyDown(field, { ctrlKey: true, key: 'Enter' });
  fireEvent.keyDown(field, { metaKey: true, shiftKey: true, key: 'Enter' });
  fireEvent.keyDown(field, { ctrlKey: true, key: 's' });
  expect(onSaved).not.toHaveBeenCalled();
  expect(run).not.toHaveBeenCalled();
  expect(check).not.toHaveBeenCalled();
});
