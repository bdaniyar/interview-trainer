import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { MarkdownLesson } from '../app/components/MarkdownLesson';
import { splitContent, splitSections } from '../app/components/lessonMarkdown';
import type { LessonData } from '../app/types';

afterEach(cleanup);

function loadLesson(directory: string): LessonData {
  const base = resolve(process.cwd(), '..', 'content', directory);
  return {
    ...JSON.parse(readFileSync(resolve(base, 'metadata.json'), 'utf8')),
    markdown: readFileSync(resolve(base, 'lesson.md'), 'utf8'),
    files: {}, interview: [],
    progress: { status: 'not_started', theory_completed: false, task_completed: false },
  };
}
const props = { theme: 'light' as const, position: 1, total: 359, onCompleteTheory: () => {}, onNavigate: () => {} };

it.each([
  ['s10-select-aliases-and-expressions', 'Показать решение SQL для самопроверки', 'id AS user_id'],
  ['s10-where-and-boolean-logic', 'Показать решение задачи для самопроверки', 'active IS TRUE'],
  ['s10-null-and-three-valued-logic', 'Показать решение задачи для самопроверки', 'country IS NULL'],
  ['s10-order-by-limit-and-offset', 'Показать решение для самопроверки', 'created_at DESC, id DESC'],
  ['s10-distinct', 'Показать решение для самопроверки', 'DISTINCT country'],
  ['s10-aggregates', 'Показать решение для самопроверки', 'COUNT(*) AS orders_count'],
  ['s10-group-by', 'Показать решение для самопроверки', 'COUNT(*) AS count'],
  ['s10-having', 'Показать решение для самопроверки', 'HAVING COUNT(*) >= 2'],
  ['s10-inner-join', 'Показать решение для самопроверки', 'o.id AS order_id'],
  ['s10-left-join', 'Показать решение для самопроверки', 'WHERE o.id IS NULL'],
  ['s10-right-and-full-outer-join', 'Показать решение для самопроверки', 'RIGHT JOIN products'],
  ['s10-self-join', 'Показать решение для самопроверки', 'm.email AS manager_email'],
  ['s10-data-modification', 'Показать решение для самопроверки', "UPDATE orders SET status = 'paid' WHERE id = 10 RETURNING id, status;"],
  ['s11-booking-concurrency', 'Показать решение для самопроверки', 'WITH claimed AS'],
  ['s10-subqueries', 'Показать решение для самопроверки', 'SELECT id,total FROM orders WHERE t'],
  ['s10-correlated-subquery', 'Показать решение для самопроверки', 'SELECT o.id,o.user_id FROM orders o'],
  ['s10-exists-vs-in', 'Показать решение для самопроверки', 'SELECT u.id,u.email FROM users u WH'],
  ['s10-cte', 'Показать решение для самопроверки', 'WITH paid_totals AS (SELECT user_id'],
  ['s10-recursive-cte', 'Показать решение для самопроверки', 'WITH RECURSIVE chain AS (SELECT id,'],
  ['s10-case', 'Показать решение для самопроверки', "SELECT id, CASE status WHEN 'paid' "],
  ['s10-set-operations', 'Показать решение для самопроверки', 'SELECT country FROM users WHERE act'],
  ['s10-window-functions', 'Показать решение для самопроверки', 'SELECT id,user_id,total,LAG(total) '],
  ['s10-row-number-rank-dense-rank', 'Показать решение для самопроверки', 'SELECT id,user_id,ROW_NUMBER() OVER'],
  ['s10-partition-by-and-window-ordering', 'Показать решение для самопроверки', 'SELECT id,user_id,SUM(total) OVER(P'],
  ['s10-lag-and-lead', 'Показать решение для самопроверки', 'SELECT id,user_id,LEAD(created_at) '],
])('keeps the graded SQL answer closed in Learn and Review: %s', (slug, summary, sql) => {
  const lesson = loadLesson(`${slug.startsWith('s11-') ? 'stage-11' : 'stage-10'}/${slug}`);
  render(<MarkdownLesson {...props} lesson={lesson} />);
  const answer = () => screen.getByText(summary).closest('details')!;
  expect(answer().open).toBe(false);
  expect(answer().textContent).toContain(sql);
  fireEvent.click(within(answer()).getByText(summary));
  expect(answer().open).toBe(true);
  review();
  expect(answer().open).toBe(false);
  learn();
  expect(answer().open).toBe(false);
});

function review() { fireEvent.click(screen.getByRole('button', { name: /Повторение/ })); }
function learn() { fireEvent.click(screen.getByRole('button', { name: /Обучение/ })); }
function parentAnswer(text: string): HTMLDetailsElement {
  const element = screen.getByText(text, { exact: false });
  const details = element.closest('details');
  expect(details).not.toBeNull();
  return details!;
}

it.each([
  ['memory-performance/copying', /После append.*\[1, 2, 3, 4\]/],
  ['stage-05/s05-instance-vs-class-attributes', /После присваивания.*level со значением 5/],
  ['functions-api/legb', /От print.*Enclosing/],
  ['concurrency/gather', /Два await подряд.*С gather/],
  ['stage-10/s10-left-join', /С фильтром в ON пять строк.*В WHERE/],
] as const)('keeps the result diagram and its alternative text in a closed answer in %s', (directory, result) => {
  render(<MarkdownLesson {...props} lesson={loadLesson(directory)} />);
  const answer = () => screen.getByAltText(result).closest('details')!;
  for (const switchMode of [review, learn]) {
    expect(answer().open).toBe(false);
    fireEvent.click(answer().querySelector('summary')!);
    expect(answer().open).toBe(true);
    expect(screen.getByRole('img', { name: result })).toBeTruthy();
    switchMode();
  }
  expect(answer().open).toBe(false);
});

it.each([
  ["functions-api/mutable-default-arguments", "default-bucket", "print(a is b, a, b)", "True [1, 2] [1, 2]"],
  ["functions-api/late-binding", "callback-region", "k = \"W\"", "['W', 'W', 'W']"],
  ["python-model/generators", "generator-steps", "n += 3", "Второй next(g) продолжает"],
  ["python-model/context-managers", "guard-paths", "guard = Guard(stop)", "enter ['in', 'caught']"],
  ["stage-05/s05-mro-and-multiple-inheritance", "handler-mro", "ApiHandler(TraceMixin, ValidateMixin, Handler)", "['trace', 'validate', 'handler']"],
  ["stage-08/s08-blocking-code-inside-async-code", "heartbeat", "await asyncio.gather(action(log), heartbeat(log))", "['begin', 'tick', 'end']"],
  ["stage-10/s10-null-and-three-valued-logic", "null-filter", "(22, 'KZ'), (23, NULL)", "Фильтр по коду оставляет только 21"],
  ["stage-10/s10-having", "having-bonus", "(9, 'cancelled', 180)", "Бонус получает только 7"],
  ["stage-10/s10-recursive-cte", "staff-chain", "(8, 5), (7, 2)", "сотрудники 7, 2, 8 и 5"],
  ["stage-10/s10-row-number-rank-dense-rank", "score-ties", "(9, 90), (7, 90)", "У 10 тройка (4, 4, 2)"],
  ["stage-11/s11-composite-indexes-and-column-order", "index-interval", "(5, 7, 10)", "ID 1, 3 и 5 лежат подряд"],
  ["stage-11/s11-mvcc-basics", "mvcc-snapshots", "A повторяет SELECT", "1 → 1 → 0"],
  ["stage-11/s11-deadlocks", "wait-cycle", "B пробует изменить строку 1", "A → B → A"],
  ["stage-11/s11-booking-concurrency", "last-seat", "В первом A делает COMMIT", "остаток 0 и одна бронь"],
  ["stage-14/s14-dependency-injection-with-depends", "request-cache", "def panel(value: int = Depends(settings))", "[1, 1] 1"],
  ["stage-14/s14-yield-dependencies", "yield-response", "/events?fail=true", "'close', 'start 200', 'stream'"],
  ["stage-16/s16-add-flush-commit-and-refresh", "flush-visibility", "Booking(room=301)", "302 []"],
  ["stage-16/s16-n-plus-1", "guest-queries", "Guest(id=2)", "[2, 0] 3"],
  ["stage-19/s19-cache-aside", "cache-aside", "source[42] = \"sold\"", "sold 2"],
  ["stage-20/s20-idempotency", "repeat-job", "{\"payload\":{\"n\":5}}", "HTTP [201, 200, 409]"],
  ["stage-20/s20-outbox-pattern", "outbox-stops", "Получатель зафиксировал эффект", "1 / 1 / 1"],
  ["stage-21/s21-volumes", "volume-handoff", "echo 9 > /tmp/progress", "Затем идут B, 42 и файла нет"],
  ["stage-22/s22-repository-working-tree-index-and-commit", "three-copies", "echo ready >note.txt", "MM note.txt"],
  ["stage-22/s22-rebase-basics", "local-replay", "echo ship >>notes", "Теперь родитель F1′ — M"],
  ["ai-stage-02/ai02-context-window-budget", "window-ledger", "Модель принимает до 24 токенов", "free 5"],
  ["ai-stage-02/ai02-tokens-and-tokenization", "token-frame", "У двух учебных токенизаторов", "A 4 True"],
  ["ai-stage-03/ai03-retries-and-rate-limits", "retry-clock", "На всё есть 5 секунд", "send 0"],
  ["ai-stage-04/ai04-schema-and-domain-model", "schema-gates", "После извлечения данных", "wire rejected"],
  ["ai-stage-05/ai05-tool-call-protocol", "call-routing", "Сначала предложен вызов", "price 3 False"],
  ["ai-stage-06/ai06-chunking-and-provenance", "chunk-offsets", "Текст документа", "0 5 'зал в'"],
  ["ai-stage-06/ai06-citations-and-abstention", "citation-recheck", "В ответе уже есть ссылка", "same version True"],
  ["ai-stage-06/ai06-cosine-similarity", "vector-angle", "Запрос", "A 1.0 4.0"],
  ["ai-stage-06/ai06-hybrid-and-rerank", "rank-fusion", "Поиск по словам", "A 1/3"],
  ["ai-stage-06/ai06-plain-python-rag", "context-route", "Документ v3 разбит", "skip"],
  ["ai-stage-08/ai08-mcp-protocol-foundations", "mcp-sessions", "Приложение (host) подключило через два", "by ID 1 tickets"],
  ["ai-stage-09/ai09-agent-regression-evals", "evaluation-split", "Система верно сообщила, что заезд в 14", "fact True"],
  ["ai-stage-09/ai09-checkpoint-persistence", "checkpoint-resume", "Поиск уже", "chat has fact field False"],
  ["ai-stage-09/ai09-interrupt-and-resume", "approval-version", "Сотрудник открыл версию 2 предложения", "resume False"],
  ["ai-stage-09/ai09-replay-idempotency", "receipt-replay", "Уведомление записано провайдером, но", "K R1 1"],
  ["ai-stage-10/ai10-ai-observability", "span-latency", "В двух трассах этапы идут без", "A search 30 generation 70"],
])('keeps the prediction visible and its diagram closed in both modes: %s', (directory, asset, input, result) => {
  const lesson = loadLesson(directory);
  const { container } = render(<MarkdownLesson {...props} lesson={lesson} />);
  const src = `/lessons/${asset}.svg`;
  expect(readFileSync(resolve(process.cwd(), 'public', src.slice(1)), 'utf8')).toContain('<svg');
  const picture = () => container.querySelector<HTMLImageElement>(`img[src="${src}"]`)!;

  for (const switchMode of [review, learn]) {
    const image = picture();
    const answer = image.closest('details')!;
    const button = answer.querySelector('summary')!;
    expect(answer.open).toBe(false);
    expect(image.alt.trim()).not.toBe('');
    expect(lesson.markdown).toContain('![' + image.alt + '](' + src + ')');
    expect(image.alt).not.toContain(result);
    expect(answer.textContent).toContain(result);

    // Keep summaries in the public text. jsdom does not lay out closed details.
    const visible = container.cloneNode(true) as HTMLElement;
    visible.querySelectorAll('details:not([open]) > :not(summary)').forEach(el => el.remove());
    expect(visible.textContent).toContain(input);
    expect(visible.textContent).not.toContain(result);
    expect(visible.querySelector(`img[src="${src}"]`)).toBeNull();

    fireEvent.click(button);
    expect(answer.open).toBe(true);
    expect(screen.getByRole('img', { name: image.alt })).toBe(image);
    fireEvent.click(button);
    expect(answer.open).toBe(false);
    fireEvent.click(button);
    switchMode();
  }
  expect(picture().closest('details')!.open).toBe(false);
});

it('lets the learner predict LEFT JOIN results before revealing the rows', () => {
  const lesson = loadLesson('stage-10/s10-left-join');
  render(<MarkdownLesson {...props} lesson={lesson} />);
  expect(screen.getByText(/предскажи, сколько строк/).closest('details')).toBeNull();
  expect(screen.getByText(/Запиши для покупателей/).closest('details')).toBeNull();
  for (const text of ['Две строки, 10 и 11', 'Всего шесть строк', 'Есть new-заказ 14',
                      'Останутся только три строки', 'Получим четыре строки']) {
    expect(parentAnswer(text).open).toBe(false);
  }
  const answer = parentAnswer('Есть new-заказ 14');
  fireEvent.click(within(answer).getByText('Сверить два прогноза и разобрать ON и WHERE'));
  expect(answer.open).toBe(true);
  expect(answer.textContent).toContain('Останутся только три строки');
});

it('keeps the Stage 8.1 answer closed in both modes and resets opened answers on mode changes', () => {
  const lesson = loadLesson('stage-08/s08-sync-concurrency-and-parallelism');
  render(<MarkdownLesson {...props} lesson={lesson} />);
  const answer = parentAnswer('Последовательное время — 1 + 4 + 2 = 7 секунд.');
  expect(answer.open).toBe(false);
  const question = 'Для ожиданий 1, 4 и 2 секунды найди последовательное и идеальное конкурентное время.';
  expect(screen.getAllByText(question)).toHaveLength(1);
  fireEvent.click(within(answer).getByText('Показать ответ'));
  expect(answer.open).toBe(true);
  review();
  const reviewAnswer = parentAnswer('Последовательное время — 1 + 4 + 2 = 7 секунд.');
  expect(reviewAnswer.open).toBe(false);
  expect(screen.queryByRole('heading', { name: 'Теория' })).toBeNull();
  fireEvent.click(within(reviewAnswer).getByText('Показать ответ'));
  expect(reviewAnswer.open).toBe(true);
  fireEvent.click(within(reviewAnswer).getByText('Показать ответ'));
  expect(reviewAnswer.open).toBe(false);
  learn();
  expect(screen.getByRole('heading', { name: 'Теория' })).toBeTruthy();
  expect(parentAnswer('Последовательное время — 1 + 4 + 2 = 7 секунд.').open).toBe(false);
});

it('keeps the to_thread explanation hidden while leaving its question visible', () => {
  render(<MarkdownLesson {...props} lesson={loadLesson('stage-08/s08-blocking-code-inside-async-code')} />);
  review();
  expect(screen.getAllByText('Почему', { exact: false }).length).toBeGreaterThan(0);
  const answer = parentAnswer('Затем to_thread получает Response вместо callable.');
  expect(answer.open).toBe(false);
  expect(screen.getByText('asyncio.to_thread(requests.get(url))')).toBeTruthy();
  fireEvent.click(within(answer).getByText('Показать ответ'));
  expect(answer.open).toBe(true);
});

it('keeps a real code prediction input public and its output behind a closed answer', () => {
  render(<MarkdownLesson {...props} lesson={loadLesson('reliability/parametrization')} />);
  review();
  const prediction = screen.getByRole('heading', { name: 'Предсказание результата кода' }).parentElement!;
  expect(prediction.querySelector('code')).toBeTruthy();
  const output = within(prediction).getByText('3 passed');
  const answer = output.closest('details')!;
  expect(answer.open).toBe(false);
  fireEvent.click(within(answer).getByText('Показать ответ'));
  expect(answer.open).toBe(true);
});

it('keeps the coding task signature, input/output examples and edge cases visible', () => {
  render(<MarkdownLesson {...props} lesson={loadLesson('stage-08/s08-sync-concurrency-and-parallelism')} />);
  review();
  for (const text of ['compare_waits(delays) -> tuple[int, int]', 'compare_waits([2, 3]) == (5, 3)', '(0, 0)', 'ValueError']) {
    expect(screen.getByText(text).closest('details')).toBeNull();
  }
});

it('does not carry an open answer into a different lesson', () => {
  const first = loadLesson('stage-08/s08-sync-concurrency-and-parallelism');
  const second = loadLesson('stage-08/s08-blocking-code-inside-async-code');
  const view = render(<MarkdownLesson {...props} lesson={first} />);
  review();
  const answer = parentAnswer('Последовательное время — 1 + 4 + 2 = 7 секунд.');
  fireEvent.click(within(answer).getByText('Показать ответ'));
  expect(answer.open).toBe(true);
  view.rerender(<MarkdownLesson {...props} lesson={second} />);
  expect(parentAnswer('Затем to_thread получает Response вместо callable.').open).toBe(false);
});

it('renders fenced code inside an answer without creating a spurious top-level section', () => {
  const lesson = loadLesson('stage-08/s08-sync-concurrency-and-parallelism');
  lesson.markdown = '# Example\n\n## Практика\n\nЧто напечатает код?\n\n<details>\n<summary>Показать ответ</summary>\n\n```python\nprint("hidden")\n## not a lesson heading\n```\n\n## Heading inside answer\n\nРазбор.\n\n</details>\n\n## Задача\n\nСигнатура и входные данные.';
  render(<MarkdownLesson {...props} lesson={lesson} />);
  review();
  expect(splitSections(lesson.markdown).sections.map(s => s.title)).toEqual(['Практика', 'Задача']);
  const answer = screen.getByText('Показать ответ').closest('details')!;
  expect(answer.open).toBe(false);
  expect(answer.querySelector('pre')).toBeTruthy();
  fireEvent.click(within(answer).getByText('Показать ответ'));
  expect(answer.open).toBe(true);
});

describe('structural authoring boundaries', () => {
  it('does not interpret literal disclosure tags in fenced code as an answer', () => {
    const source = '```html\n<details><summary>Example</summary>\ntext\n</details>\n```';
    expect(splitContent(source)).toEqual([{ kind: 'markdown', body: source }]);
  });
  it('keeps an unclosed authored answer hidden and handles nested disclosures', () => {
    const unclosed = splitContent('Question\n<details><summary>Показать ответ</summary>\nsecret');
    expect(unclosed[1]).toEqual({ kind: 'answer', summary: 'Показать ответ', body: 'secret' });
    const nested = '<details><summary>Outer</summary>\n<details><summary>Inner</summary>\nsecret\n</details>\n</details>';
    const outer = splitContent(nested)[0];
    expect(outer.kind).toBe('answer');
    expect(splitContent(outer.body)[0]).toEqual({ kind: 'answer', summary: 'Inner', body: 'secret' });
  });
});

it.each([
  ['stage-02/s02-set-and-frozenset', 'requested =', 'granted ='],
  ['stage-02/s02-choosing-a-collection', 'ordered_ids =', '[5, 3, 5]'],
  ['stage-02/s02-sorting', 'users =', '"score": 10'],
  ['stage-03/s03-global-and-nonlocal', 'def make_counter', 'second = make_counter()'],
  ['functions-api/decorators', 'def profile', 'False, True'],
  ['stage-03/s03-decorator-factory-and-decorator-arguments', 'def labelled', 'health("ready")'],
  ['stage-04/s04-generator-expression-vs-list-comprehension', 'def square', 'next(lazy)'],
  ['stage-04/s04-try-except-else-finally', 'def parse', 'parse("bad")'],
  ['stage-04/s04-raising-and-re-raising', 'def load_id', 'load_id("x")'],
  ['stage-05/s05-class-instance-and-attributes', 'class User', 'alice.kind ='],
  ['stage-05/s05-methods-and-self', 'class Counter', 'counter.increment(2)'],
  ['functions-api/dataclasses', 'class Booking', 'Booking(15)'],
  ['stage-23/s23-reading-searching-logs-and-files', 'ERROR r170 busy', 'ERROR r17 timeout'],
])('keeps prediction inputs visible before revealing help in Review: %s', (path, context, input) => {
  const { container } = render(<MarkdownLesson {...props} lesson={loadLesson(path)} />);
  review();
  const practice = container.querySelector('[data-section="практика"]')!;
  const help = practice.querySelectorAll('details');
  expect(help.length).toBeGreaterThanOrEqual(2);
  expect(Array.from(help).every(block => !block.open)).toBe(true);
  const prompt = practice.cloneNode(true) as Element;
  prompt.querySelectorAll('details').forEach(block => block.remove());
  expect(prompt.textContent).toContain(context);
  expect(prompt.textContent).toContain(input);
  fireEvent.click(help[0].querySelector('summary')!);
  expect(help[0].open).toBe(true);
  expect(help[help.length - 1].open).toBe(false);
});

it.each([
  ['stage-13/s13-jwt-pitfalls', 'PyJWT==2.15.1', 'python main.py',
    ['def issue(', 'def validate_for_api(', 'def count_reads(', 'billing-api', 'student-7'], '[1, 0, 0, 0]'],
  ['stage-32/s32-why-python-and-fastapi', 'fastapi==0.116.1', 'python demo.py',
    ['class NewPost(', 'saved = []', 'TestClient', '"community_id": 0', '"community_id": 12'], '422 0'],
  ['stage-32/s32-websockets-plus-redis-pub-sub', 'httpx==0.28.1', 'python demo.py',
    ['"B1": "notes"', '"B2": "notes"', '"C": "books"', '/test-events/notes/16', 'websocket_connect'], 'В первом запуске получишь'],
  ['stage-32/s32-alembic', 'alembic==1.19.1', 'python demo.py',
    ['sqlite://', 'CREATE TABLE ticket', 'INSERT INTO ticket', 'UPDATE ticket SET priority=2 WHERE priority IS NULL', 'batch_alter_table'], 'IntegrityError'],
] as const)('shows the standalone starter in Review before revealing the outcome: %s', (path, dependency, command, inputs, result) => {
  const { container } = render(<MarkdownLesson {...props} lesson={loadLesson(path)} />);
  review();
  const practice = container.querySelector('[data-section="практика"]')!;
  const help = practice.querySelectorAll('details');
  expect(help.length).toBeGreaterThanOrEqual(2);
  expect(practice.textContent).toContain(result);
  const prompt = practice.cloneNode(true) as Element;
  prompt.querySelectorAll('details').forEach(block => block.remove());
  expect(prompt.textContent).toContain(dependency);
  expect(prompt.textContent).toContain(command);
  const program = prompt.querySelector('pre code')!.textContent;
  for (const input of inputs) expect(program).toContain(input);
  expect(prompt.textContent).not.toContain(result);
  expect(Array.from(container.querySelectorAll('details[open]'))).toHaveLength(0);
  fireEvent.click(help[0].querySelector('summary')!);
  expect(help[0].open).toBe(true);
  expect(help[help.length - 1].open).toBe(false);
});

it('explains both XP awards for a Python task with five XP in the catalog', () => {
  const lesson = loadLesson('stage-03/s03-method-and-class-decorators');
  const { rerender } = render(<MarkdownLesson {...props} lesson={{ ...lesson, workspace_kind: 'python' }} />);
  const xp = 'Теория +5 XP · Check +20 XP';
  expect(screen.getByText(xp)).toBeTruthy();

  rerender(<MarkdownLesson {...props} lesson={{ ...lesson, has_task: false }} />);
  expect(screen.queryByText(xp)).toBeNull();
  expect(screen.getByText('+5 XP')).toBeTruthy();

  rerender(<MarkdownLesson {...props} lesson={{ ...lesson, workspace_kind: 'sql' }} />);
  expect(screen.queryByText(xp)).toBeNull();
  rerender(<MarkdownLesson {...props} lesson={{ ...lesson, xp: 25 }} />);
  expect(screen.getByText('+25 XP')).toBeTruthy();
});
