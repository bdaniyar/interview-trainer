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
