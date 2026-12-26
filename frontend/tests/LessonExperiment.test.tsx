import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { afterEach, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { MarkdownLesson } from '../app/components/MarkdownLesson';
import { LessonExperiment } from '../app/experiments/LessonExperiment';
import type { LessonData } from '../app/types';

const activities = [
  'memory-performance/copying',
  'functions-api/mutable-default-arguments',
  'concurrency/gather',
  'stage-10/s10-left-join',
  'stage-16/s16-add-flush-commit-and-refresh',
  'stage-20/s20-idempotency',
  'ai-stage-02/ai02-context-window-budget',
  'ai-stage-06/ai06-cosine-similarity',
  'ai-stage-06/ai06-chunking-and-provenance',
  'ai-stage-06/ai06-hybrid-and-rerank',
  'ai-stage-06/ai06-plain-python-rag',
  'ai-stage-09/ai09-checkpoint-persistence',
];

function loadLesson(directory: string): LessonData {
  const base = resolve(process.cwd(), '..', 'content', directory);
  return {
    ...JSON.parse(readFileSync(resolve(base, 'metadata.json'), 'utf8')),
    markdown: readFileSync(resolve(base, 'lesson.md'), 'utf8'),
    files: {}, interview: [],
    progress: { status: 'not_started', theory_completed: false, task_completed: false },
  };
}
const props = { theme: 'light' as const, position: 1, total: 359, onCompleteTheory: vi.fn(), onNavigate: vi.fn() };
afterEach(cleanup);

it.each(activities)('only mounts a fresh experiment in Learn for %s', directory => {
  const lesson = loadLesson(directory);
  const { container, rerender } = render(<MarkdownLesson {...props} lesson={lesson} />);
  const open = () => fireEvent.click(screen.getByRole('button', { name: /Эксперимент/ }));
  expect(container.querySelectorAll('.experiment')).toHaveLength(1);
  expect(container.querySelector('.lab-body')).toBeNull();
  open();
  const run = screen.getByRole('button', { name: 'Выполнить' });
  expect(run.hasAttribute('disabled')).toBe(true);
  expect(container.querySelector('.lab-result')).toBeNull();
  fireEvent.click(screen.getAllByRole('radio')[0]);
  fireEvent.click(run);
  expect(container.querySelector('.lab-result')).toBeTruthy();
  fireEvent.click(screen.getByRole('button', { name: /Повторение/ }));
  expect(container.querySelector('.experiment')).toBeNull();
  fireEvent.click(screen.getByRole('button', { name: /Обучение/ }));
  open();
  expect(container.querySelector('input:checked[type=radio], .lab-result')).toBeNull();

  const next = loadLesson(activities[(activities.indexOf(directory) + 1) % activities.length]);
  rerender(<MarkdownLesson {...props} lesson={next} />);
  expect(container.querySelector('.lab-toggle')?.getAttribute('aria-expanded')).toBe('false');
  expect(props.onCompleteTheory).not.toHaveBeenCalled();
  expect(props.onNavigate).not.toHaveBeenCalled();
});

it('ignores prototype keys, paths and experiment directives in free-form content', () => {
  for (const slug of ['__proto__', 'constructor', './python', '../copying']) {
    expect(render(<LessonExperiment slug={slug} />).container.childElementCount).toBe(0);
  }
  const lesson = { ...loadLesson(activities[0]), slug: 'unregistered', markdown: '<LessonExperiment slug="copying" />' };
  const { container } = render(<MarkdownLesson {...props} lesson={lesson} />);
  expect(container.querySelector('.experiment')).toBeNull();
});
