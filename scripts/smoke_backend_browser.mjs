// Exercises a real browser tab in smoke_sql_browser.mjs. Only the optional
// --recreate-backend step controls Docker, and only on the disposable CI stack.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { readFile } from 'node:fs/promises';

const rows = "Array.from(document.querySelectorAll('.sql-output tbody tr'), tr => Array.from(tr.cells, td => td.textContent))";
const sqlEditor = "window.__phase8aMonaco.editor.getEditors().find(e => e.getDomNode()?.closest('.sql-editor'))";
const hidden = "document.querySelector('.lesson-reader .answer-reveal') && !document.querySelector('.lesson-reader details[open], .solution-popover')";

export async function checkExplorer({ api, evaluate, until, click, type, submit }, slug) {
  await until(hidden);
  await click('.sql-help summary');
  const help = await evaluate("document.querySelector('.sql-help[open]').innerText");
  for (const label of ['База данных', 'orders', 'users (id)', 'Run', 'Check', 'Reset']) {
    assert.ok(help.includes(label), 'Missing SQL guidance for ' + label);
  }
  await click('.sql-help summary');
  await click('[role="tab"][id$="-database"]');
  await until("document.querySelector('.sql-explorer select')?.value === 'users'");
  await evaluate(`(() => {
    const tab = document.querySelector('.sql-explorer select');
    tab.value = 'orders';
    tab.dispatchEvent(new Event('change', {bubbles:true}));
  })()`);
  await until(`document.querySelector('.sql-relationships')?.innerText.includes('FK (user_id)') &&
    document.querySelector('.sql-output header')?.innerText.includes('Данные: orders')`);
  assert.match(await evaluate("document.querySelector('.sql-relationships').innerText"), /PK \(id\)/);
  assert.ok(await evaluate(`${rows}.some(([id, user]) => id === '12' && user === '2')`));
  await click('.sql-relationships button');
  await until(`document.querySelector('.sql-explorer select')?.value === 'users' &&
    ${rows}.some(([id, email]) => id === '2' && email === 'b@example.com')`);
  await click('[role="tab"][id$="-editor"]');

  // The starter is legal SQL but doesn't satisfy the alias requirement.
  await submit(false, `${rows}.length === 4`);
  await submit(true, "document.querySelector('.sql-check-feedback.failed li')?.textContent.includes('user_id')");
  assert.equal((await api('/api/sql/lessons/' + slug)).completed, false);
  // This passes on shop-v1 alone. Hidden fixtures must reject it without leaking rows.
  await type('.sql-editor textarea', 'SELECT id AS user_id, email FROM users WHERE id <= 4');
  await submit(true, "document.querySelector('.sql-check-feedback.failed li')?.textContent.includes('строк')");
  const feedback = await evaluate("document.querySelector('.sql-check-feedback').innerText");
  assert.doesNotMatch(feedback, /@example|users-v1|reference_sql|seed_file/);
  assert.equal((await api('/api/sql/lessons/' + slug)).completed, false);

  await type('.sql-editor textarea', 'SELECT id, FROM users');
  await submit(false, "document.querySelector('.sql-diagnostic')?.innerText.includes('42601')");
  await until(`window.__phase8aMonaco.editor.getModelMarkers({ resource: ${sqlEditor}.getModel().uri,
    owner: 'pythoria-sql' }).some(m => m.startColumn === 12 && m.startLineNumber === 1)`);
  console.log(JSON.stringify({sqlIntro: true, explorerOrder12: 'user 2', starterRejected: true,
    publicOnlyRejected: true, sqlSyntaxMarker: '42601'}));
}

export async function checkSqlRows(evaluate, slug) {
  if (slug === 's10-select-aliases-and-expressions') {
    assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('.sql-output th'), th => th.firstChild.textContent)"),
      ['user_id', 'email']);
    assert.equal(await evaluate(`${rows}.length`), 4);
  } else if (slug === 's10-left-join') {
    assert.deepEqual(await evaluate(rows), [['3', 'c@example.com']]);
  } else if (slug === 's10-window-functions') {
    assert.deepEqual(await evaluate(`${rows}.map(([id,,,lag]) => [id, lag])`),
      [['10','NULL'], ['11','100.00'], ['12','NULL'], ['13','200.00'], ['14','NULL']]);
  } else if (slug === 's10-lag-and-lead') {
    assert.deepEqual(await evaluate(`${rows}.map(([id,,lead]) => [id, lead])`),
      [['10','2026-02-02T00:00:00Z'], ['11','NULL'], ['12','2026-02-04T00:00:00Z'], ['13','NULL'], ['14','NULL']]);
  }
}

export async function resetProjection({ evaluate, until, click }, query) {
  await click('.sql-toolbar button[title="Восстановить исходные данные"]');
  await until(`document.querySelector('.sql-footer')?.innerText.includes('сессия активна') &&
    !document.querySelector('.sql-output table') && document.querySelector('.sql-task-completed')`);
  assert.equal(await evaluate(`${sqlEditor}.getModel().getValue()`), query);
  await click('[role="tab"][id$="-database"]');
  await until(`${rows}.length === 4 && document.querySelector('.sql-relationships')`);
  console.log(JSON.stringify({sqlReset: true, restoredRows: 4, solvedAndDraftPreserved: true}));
}

function recreateBackend(frontendOrigin, apiOrigin) {
  const project = 'pythoria-browser-ci';
  assert.equal(process.env.COMPOSE_PROJECT_NAME, project);
  assert.equal(process.env.COMPOSE_FILE, 'docker-compose.yml:docker-compose.sql-workspace-test.yml:docker-compose.browser-progress.yml');
  assert.equal(frontendOrigin, 'http://localhost:13000');
  assert.equal(apiOrigin, 'http://localhost:18080');
  const docker = (...args) => execFileSync('docker', args, {encoding:'utf8'}).trim();
  const container = () => {
    const id = docker('compose', 'ps', '--no-trunc', '-q', 'backend');
    assert.match(id, /^[a-f0-9]{64}$/);
    assert.equal(docker('compose', 'port', 'backend', '8000'), '127.0.0.1:18080');
    const mounts = JSON.parse(docker('inspect', '-f', '{{json .Mounts}}', id));
    assert.ok(mounts.some(m => m.Type === 'volume' && m.Destination === '/data' &&
      m.Name === project + '_smoke_progress'), 'Expected a dedicated disposable /data volume');
    return id;
  };
  const before = container();
  docker('compose', 'up', '-d', '--no-deps', '--force-recreate', '--wait', '--wait-timeout', '90', 'backend');
  const after = container();
  assert.notEqual(after, before);
  console.log(JSON.stringify({backendBefore: before, backendAfter: after, volume: project + '_smoke_progress'}));
}

// Exercise a real SQLAlchemy Session in the offline Python sandbox. A mistaken
// commit and a flush both assign id=1. Only rollback distinguishes the effects.
const demo = `
if __name__ == "__main__":
    from sqlalchemy import create_engine
    from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

    class Base(DeclarativeBase):
        pass

    class Booking(Base):
        __tablename__ = "bookings"
        id: Mapped[int] = mapped_column(primary_key=True)

    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        key = add_and_flush(session, Booking()).id
        session.rollback()
        print("booking", key, "exists", session.get(Booking, key) is not None)
`;

// Read the response from the actual Run click. Terminal text also contains the
// command, exit status and elapsed time, any of which can match a substring.
export async function checkDemoRun({ ws, sessionId, apiOrigin, call }, slug, expected, run) {
  const requests = [];
  const observe = event => {
    const message = JSON.parse(event.data);
    if (message.sessionId !== sessionId || message.method !== 'Network.requestWillBeSent') return;
    const { request, requestId } = message.params;
    if (request.method === 'POST' && request.url === apiOrigin + '/api/run') requests.push(requestId);
  };
  ws.addEventListener('message', observe);
  try {
    await run();
  } finally {
    ws.removeEventListener('message', observe);
  }
  assert.equal(requests.length, 1, slug + ' expected exactly one Run');
  const request = { requestId: requests[0] };
  const { postData } = await call('Network.getRequestPostData', request);
  assert.equal(JSON.parse(postData).lesson_slug, slug);
  const { body, base64Encoded } = await call('Network.getResponseBody', request);
  const execution = JSON.parse(base64Encoded ? Buffer.from(body, 'base64').toString() : body);
  assert.equal(execution.exit_code, 0, execution.stderr);
  assertDemoStdout(slug, execution.stdout, expected);
}

export function assertDemoStdout(slug, stdout, expected) {
  const lines = stdout.replace(/\r\n/g, '\n').replace(/\n$/, '').split('\n');
  assert.deepEqual(lines, expected, slug + ' stdout');
}

export async function backendWalkthrough({
  api, evaluate, until, selectLesson, call, click, typePython, type, frontendOrigin, apiOrigin, recreate, ws, sessionId,
}, [sqlSlug, taskId, sqlDraft]) {
  const slug = 's16-add-flush-commit-and-refresh';
  const path = '/api/lessons/' + slug;
  const lesson = await api(path);
  const before = (await api('/api/course')).summary.xp;
  const editor = "window.__phase8aMonaco.editor.getEditors().find(e => e.getDomNode()?.closest('.editor-panel'))";
  const read = `${editor}?.getModel()?.getValue()`;
  const reference = await readFile(new URL('../content/stage-16/' + slug + '/solution/main.py', import.meta.url), 'utf8');
  const solution = reference + demo;
  const draft = solution + '# preserved after restarting the backend';
  const command = async text => {
    await type('.terminal-command input', text);
    await click('.terminal-command button');
  };
  const submit = async (action, expected) => {
    await command('clear');
    await until("document.querySelector('.terminal-result-summary')?.textContent === ''");
    await click('.workspace-actions .' + action + '-button');
    await until(`!document.querySelector('.workspace-actions .${action}-button').disabled && (${expected})`);
  };
  const run = (text, code = 0) => submit('run', `document.querySelector('.terminal-result-summary')?.textContent === 'exit ${code}'
    && document.querySelector('.terminal-panel')?.innerText.includes(${JSON.stringify(text)})`);
  const reject = async () => {
    await submit('check', "document.querySelector('.terminal-result-summary .failed')");
    assert.equal((await api(path)).progress.task_completed, false);
    assert.equal((await api('/api/course')).summary.xp, before);
  };

  // Simulate opening pytest before its runnable starter was published.
  const pytestPath = '/api/lessons/pytest';
  const oldFiles = {
    'main.py': '"""Заготовка для урока: pytest."""\n\n\ndef main():\n    raise NotImplementedError("Задача будет добавлена позже")\n',
    'notes.py': '# Мои заметки\n',
  };
  const example = await readFile(new URL('../content/reliability/pytest/starter/main.py', import.meta.url), 'utf8');
  await api(pytestPath + '/files', { files: oldFiles }, 'PUT');
  await selectLesson((await api(pytestPath)).title, 'pytest');
  await until(`${editor}?.getModel()?.uri.toString().includes('pytest/main.py') && document.querySelector('.open-example')`);
  assert.equal(await evaluate(read), oldFiles['main.py']);
  await click('.open-example');
  await until(`${editor}?.getModel()?.uri.toString().includes('pytest/example.py')`);
  assert.equal(await evaluate(read), example);
  assert.equal(await evaluate("document.querySelector('.workspace-actions .check-button').disabled"), true);
  await run('2 passed');
  assert.deepEqual((await api(pytestPath)).files, { ...oldFiles, 'example.py': example });
  assert.equal((await api('/api/course')).summary.xp, before);

  await selectLesson(lesson.title, slug);
  await until(`${editor}?.getModel()?.uri.toString().includes('${slug}/main.py') && ${hidden}`);
  assert.equal(await evaluate(read), lesson.files['main.py']);
  assert.equal(lesson.progress.task_completed, false);
  await evaluate(`(() => {
    const resizer = document.querySelector('.terminal-resizer');
    const y = resizer.getBoundingClientRect().top;
    resizer.dispatchEvent(new PointerEvent('pointerdown', {bubbles:true, clientY:y}));
    window.dispatchEvent(new PointerEvent('pointermove', {clientY:y-250}));
    window.dispatchEvent(new PointerEvent('pointerup'));
  })()`);
  await until("document.querySelector('.terminal-panel')?.getBoundingClientRect().height >= 350");
  await command('pwd');
  await until("document.querySelector('.terminal-result-summary')?.textContent === 'exit 0' && document.querySelector('.terminal-panel')?.innerText.includes('/workspace')");
  await reject();
  await typePython('def broken(:');
  await run('SyntaxError', 1);
  await typePython(solution.replace('session.flush()', 'session.commit()'));
  await run('booking 1 exists True');
  await reject();
  await typePython(solution);
  await command('clear');
  await command('python main.py');
  await until("document.querySelector('.terminal-result-summary')?.textContent === 'exit 0' && document.querySelector('.terminal-panel')?.innerText.includes('booking 1 exists False')");
  await run('booking 1 exists False');
  await submit('check', "document.querySelector('.terminal-result-summary .passed')");
  await until("document.querySelector('.lesson-title-row .status-pill.completed')");
  assert.equal(await evaluate(hidden), true);
  await click('.solution-button');
  await until("document.querySelector('.solution-popover code')");
  assert.equal(await evaluate("document.querySelector('.solution-popover code').textContent"), reference);
  await click('.solution-popover button');
  await typePython(draft);
  await click('.workspace-actions .toolbar-button:not(.solution-button)');
  await until("document.querySelector('.workspace-actions .save-status:not(.dirty)')");

  const verify = async () => {
    const python = await api(path);
    assert.equal(python.progress.task_completed, true);
    assert.equal(python.files['main.py'], draft);
    assert.deepEqual((await api(pytestPath)).files, { ...oldFiles, 'example.py': example });
    assert.equal((await api('/api/course')).summary.xp, before + 20);
    assert.equal((await api('/api/sql/lessons/' + sqlSlug)).completed, true);
  };
  await verify();
  if (recreate) {
    await call('Page.navigate', {url:'about:blank'});
    await until("location.href === 'about:blank'");
    recreateBackend(frontendOrigin, apiOrigin);
    await call('Page.navigate', {url: frontendOrigin + '/?lesson=' + slug});
  } else {
    const previous = await evaluate('performance.timeOrigin');
    await call('Page.reload');
    await until(`performance.timeOrigin !== ${previous}`);
  }
  await until("typeof window.require === 'function' && document.querySelector('.editor-panel textarea') && document.querySelector('.lesson-title-row .status-pill.completed')");
  await evaluate(`new Promise((resolve,reject) => window.require(['vs/editor/editor.main'],
    loaded => {window.__phase8aMonaco = loaded.m || loaded; resolve(true)}, reject))`);
  assert.equal(await evaluate(read), draft);
  if (recreate) {
    // Only the freshly recreated disposable stack. Refuse to submit if a real key is present.
    execFileSync('docker', ['compose', 'exec', '-T', 'backend', 'python', '-c',
      'import os, sys; sys.exit(bool(os.getenv("OPENAI_API_KEY")))']);
    await click('.mentor-button');
    await until("document.querySelector('#mentor-question')");
    assert.deepEqual(await evaluate("Array.from(document.querySelectorAll('#mentor-dialog input[type=checkbox]'), el => el.checked)"),
      [false, false]);
    await type('#mentor-question', 'Для чего нужен flush?');
    await until("document.querySelector('#mentor-dialog button[type=submit]:enabled')");
    await click('#mentor-dialog button[type=submit]');
    await until("document.querySelector('#mentor-dialog [role=alert]')?.innerText.includes('не настроен')");
    await click('#mentor-dialog header button');
    assert.equal(await evaluate(read), draft);
    console.log(JSON.stringify({mentorUnconfigured: true, draftUnchanged: true}));
  }
  await verify();
  // These lessons expose Run without Check. Test the actual starter in a new
  // Python sandbox, including two spawned workers and the parent's empty list.
  const xpAfterCheck = (await api('/api/course')).summary.xp;
  for (const [demoSlug, expected] of [
    ['threads', ['300']],
    ['processes', ['[4, 9, 16]', '[]']],
    ['thread-pool', ['[450, 120]']],
  ]) {
    const demoLesson = await api('/api/lessons/' + demoSlug);
    assert.equal(demoLesson.has_task, false);
    await selectLesson(demoLesson.title, demoSlug);
    await until(`${editor}?.getModel()?.uri.toString().includes('${demoSlug}/main.py')`);
    assert.equal(await evaluate(read), demoLesson.files['main.py']);
    assert.equal(await evaluate("document.querySelector('.workspace-actions .check-button').disabled"), true);
    await checkDemoRun({ ws, sessionId, apiOrigin, call }, demoSlug, expected, () => run(expected[0]));
    const output = await evaluate("document.querySelector('.terminal-panel').innerText");
    for (const line of expected) assert.ok(output.includes(line), demoSlug + ' missing ' + line);
    assert.equal((await api('/api/course')).summary.xp, xpAfterCheck);
    console.log(JSON.stringify({demoSlug, run: true, expected, checkDisabled: true, xpUnchanged: true}));
  }
  // External projects still use the regular notes editor. A fresh lesson
  // must provide a file even before the first keystroke or autosave gets 422.
  const walkthroughs = ['s20-broker-fundamentals', 's20-rabbitmq-basics', 's20-kafka-basics',
    's27-microservices', 's27-repository-pattern', 's27-adapter'];
  for (const name of walkthroughs) {
    const path = '/api/lessons/' + name;
    const page = await api(path);
    assert.ok(page.files['main.py']?.trim(), name);
    await selectLesson(page.title, name);
    await until(`${editor}?.getModel()?.uri.toString().includes('${name}/main.py')`);
    assert.equal(await evaluate(read), page.files['main.py']);
    assert.equal(await evaluate("document.querySelector('.workspace-actions .check-button').disabled"), true);
    // Save a distinct note through Monaco, without invoking Run or a manual save.
    const note = '# My notes on ' + name;
    await typePython(note);
    await until(`${read} === ${JSON.stringify(note)} && document.querySelector('.save-status')?.textContent === 'Сохранено'`);
    const deadline = Date.now() + 15000;
    while ((await api(path)).files['main.py'] !== note) {
      assert.ok(Date.now() < deadline, 'Autosave timed out in ' + name);
      await new Promise(resolve => setTimeout(resolve, 250));
    }
  }
  for (const name of walkthroughs) {
    assert.equal((await api('/api/lessons/' + name)).files['main.py'], '# My notes on ' + name);
  }
  assert.equal((await api('/api/course')).summary.xp, xpAfterCheck);
  console.log(JSON.stringify({externalLessonDrafts: walkthroughs.length, autosave: true, xpUnchanged: true}));
  await selectLesson((await api('/api/lessons/' + sqlSlug)).title, sqlSlug);
  await until(`document.querySelector('.sql-task-completed') && document.querySelector('.sql-footer')?.textContent.includes('сессия активна')
    && ${sqlEditor}?.getModel()?.uri.toString().includes('${taskId}')`);
  assert.equal(await evaluate(`${sqlEditor}.getModel().getValue()`), sqlDraft);
  assert.equal(await evaluate("document.querySelector('.editor-panel, .terminal-panel') === null"), true);
  console.log(JSON.stringify({slug, terminal:['pwd', 'python main.py'], syntaxError:true, commitRejected:true, starterRejected:true,
    flushPassed:true, xp:20, solutionRevealed:true, backendRecreated:recreate, serverFilesAndProgress:true,
    browserSqlDraft:true, sqlCheckProgress:true}));
}

// Review must supply the exercise inputs even on a narrow screen. Opening
// one hint must leave the explanation closed.
export async function reviewInputs({api, selectLesson, evaluate, until, size}) {
  const examples = [
    ['s02-sorting', ['users =', '"score": 10'], '[2, 1, 3]'],
    ['s23-reading-searching-logs-and-files', ['ERROR r170 busy', 'ERROR r17 timeout'], "rg -n '^ERROR r17 '"],
    ['s13-jwt-pitfalls', ['def issue(', 'def validate_for_api(', 'def count_reads('], '[1, 0, 0, 0]'],
    ['s32-why-python-and-fastapi', ['class NewPost(', 'saved = []', '"community_id": 12'], '422 0'],
    ['s32-websockets-plus-redis-pub-sub', ['"B2": "notes"', '/test-events/notes/16'], 'В первом запуске получишь'],
    ['s32-alembic', ['CREATE TABLE ticket', 'UPDATE ticket SET priority=2 WHERE priority IS NULL'], 'IntegrityError'],
  ];
  const mode = label => evaluate(`Array.from(document.querySelectorAll('.lesson-mode-switch button'))
    .find(b => b.textContent.includes(${JSON.stringify(label)})).click()`);
  for (const [slug, inputs, answer] of examples) {
    const {title} = await api('/api/lessons/' + slug);
    await selectLesson(title, slug);
    await until(`document.querySelector('.lesson-title-row h1')?.textContent === ${JSON.stringify(title)}`);
    await size(390, 844, true);
    await until("document.querySelector('.course-sidebar').getBoundingClientRect().right <= 0");
    await mode('Повторение');
    await until("document.querySelector('.lesson-reader .review-intro')");
    const result = await evaluate(`(() => {
      const section = document.querySelector('.lesson-reader [data-section="практика"]');
      const help = [...section.querySelectorAll('details')];
      const code = [...section.querySelectorAll('pre')].filter(el => !el.closest('details') && el.getClientRects().length);
      const before = {
        width: window.innerWidth,
        inputs: code.map(el => el.textContent).join(' '),
        prompt: section.innerText,
        explanation: help.at(-1)?.textContent,
        hidden: !document.querySelector('.lesson-reader details[open]'),
      };
      help[0].querySelector('summary').click();
      return {...before, hintOnly: help.length >= 2 && help[0].open && !help.at(-1).open};
    })()`);
    assert.equal(result.width, 390, slug);
    for (const input of inputs) assert.ok(result.inputs.includes(input), slug + ' missing ' + input);
    assert.ok(result.explanation.includes(answer), slug + ' missing explanation');
    assert.ok(result.hidden && !result.prompt.includes(answer) && result.hintOnly, slug + ' premature answer');
    await mode('Обучение');
    await size(1720, 1050);
    await until("document.querySelector('.course-sidebar').getBoundingClientRect().left >= -0.5");
    console.log(JSON.stringify({review: slug, inputsVisible: true, hintOnly: true, width: result.width}));
  }
}
