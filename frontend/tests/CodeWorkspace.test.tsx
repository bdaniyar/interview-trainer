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
