import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';

const r5Labs = [
  {
    slug: 'ai09-langgraph-state-model',
    command: 'python trace_demo.py',
    starterOutput: ['hotel-handbook#arrival', 'parking', 'abstain'],
    solutionOutput: ['hotel-handbook#arrival', 'parking', 'abstain'],
    tests: 10,
    boundary: [
      'синтетическими данными и стандартной библиотекой',
      'относится к проекту P8',
    ],
  },
  {
    slug: 'ai09-checkpoint-persistence',
    command: 'python main.py',
    starterOutput: 'not_implemented',
    solutionOutput: 'doc-41',
    tests: 16,
    boundary: [
      'Браузерная задача моделирует чтение контрольной точки на стандартной библиотеке Python.',
      'Перезапуск процесса проверяется в локальном проекте P8 с LangGraph и SQLite.',
    ],
  },
  {
    slug: 'ai09-interrupt-and-resume',
    command: 'python main.py',
    starterOutput: 'not_implemented',
    solutionOutput: ['current: approved', 'stale: pending', 'wrong reviewer: pending'],
    tests: 11,
    boundary: ['используется стандартная библиотека Python 3.12', 'Реальный SDK отдельно', 'практика P8'],
  },
  {
    slug: 'ai09-replay-idempotency',
    command: 'python main.py',
    starterOutput: 'not_implemented',
    solutionOutput: [
      "deduplicate=True: {'status': 'sent', 'receipt': 1}; effects=1",
      "deduplicate=False: {'status': 'reconcile', 'receipt': None}; effects=1",
    ],
    tests: 8,
    boundary: [
      'Квитанция получена',
      'SQLite относится к учебному провайдеру',
      'В браузерной лабораторной не используются настоящие платежи',
    ],
  },
  {
    slug: "ai09-agent-regression-evals",
    command: "python main.py",
    starterOutput: "housekeeping: effects=0/0 ok",
    solutionOutput: "duplicate-notice: effects=2/1 mismatch",
    tests: 17,
    boundary: ["Практика", "Шпаргалка"],
  },
  {
    slug: "ai09-ai-security-regressions",
    command: "python main.py",
    starterOutput: "reference-1: allow",
    solutionOutput: "reference-2: deny",
    tests: 17,
    boundary: ["Практика", "Шпаргалка"],
  },
  {
    slug: "ai09-stateful-workflow-project",
    command: "python main.py",
    starterOutput: "not_implemented",
    solutionOutput: ["delivery: recover_receipt", "delivery: reconcile", "completed: policy_failure"],
    tests: 21,
    boundary: ["Практика", "Шпаргалка"],
  },
  {
    slug: "ai10-production-ai-contracts",
    command: "python main.py",
    starterOutput: "not_implemented",
    solutionOutput: ["\"adapter\": \"grounded\"", "\"status\": \"offline_fixture\""],
    tests: 16,
    boundary: ["Практика", "Шпаргалка"],
  },
  {
    slug: "ai10-ai-background-jobs",
    command: "python main.py",
    starterOutput: "not_implemented",
    solutionOutput: ["\"active_version\": \"v2\"", "\"attempt\": 2", "\"status\": \"active\""],
    tests: 16,
    boundary: ["Практика", "Шпаргалка"],
  },
  {
    slug: "ai10-ai-cache-and-quota",
    command: "python main.py",
    starterOutput: "Остаток: 5",
    solutionOutput: ["Ключ сохранился после смены ACL: False", "pending_reconciliation", "Остаток: 3"],
    tests: 15,
    boundary: ["Практика", "Шпаргалка"],
  },
  {
    slug: "ai10-ai-observability",
    command: "python main.py",
    starterOutput: "Дополни summarize_observations",
    solutionOutput: "\"warm_latency\": {\"n\": 2, \"p50\": 40, \"p95\": 90}",
    tests: 17,
    boundary: ["Практика", "Шпаргалка"],
  },
  {
    slug: "ai10-model-migration-ci",
    command: "python main.py",
    starterOutput: "Дополни evaluate_migration",
    solutionOutput: "\"regressions\": [\"no-access\"]",
    tests: 13,
    boundary: ["Практика", "Шпаргалка"],
  },
  {
    slug: "ai10-ai-deployment-recovery",
    command: "python main.py",
    starterOutput: "Дополни audit_restore",
    solutionOutput: "\"stale_layers\": {\"cache\": 1}",
    tests: 15,
    boundary: ["Практика", "Шпаргалка"],
  },
  {
    slug: "ai10-production-capstone-review",
    command: "python main.py",
    starterOutput: "Дополни review_capstone",
    solutionOutput: "\"failed_gates\": [\"agent\"]",
    tests: 21,
    boundary: ["Практика", "Шпаргалка"],
  },
];

const representativeLabs = [
  { slug: 'ai08-multi-tool-agent-project', tests: 9 },
  { slug: 'ai06-document-rag-project', tests: 13 },
  { slug: 'ai05-booking-assistant-project', tests: 22 },
  { slug: 'ai04-extraction-api', tests: 14 },
];

export async function aiWalkthrough({ call, evaluate, until, click, typePython, type, api, size, frontendOrigin, r5Only = false, labSlug }) {
  const curriculum = JSON.parse(await readFile(new URL('../content/ai_curriculum.json', import.meta.url), 'utf8'));
  const stages = curriculum.stages.map(stage => {
    const published = stage.lessons.filter(lesson => lesson.status === 'published').map(lesson => lesson.slug);
    return { slug: stage.slug, published, planned: stage.lesson_count - published.length };
  });
  const publishedStages = stages.filter(stage => stage.published.length > 0);
  const bundleStages = new Map(publishedStages.flatMap(stage => stage.published.map(slug => [slug, stage.slug])));
  const backend = 'is-vs-eq';
  const concept = 'ai01-ai-roles-and-boundaries';
  const selectLesson = async (item) => {
    await type('.lesson-search input', item.title);
    const button = `Array.from(document.querySelectorAll('.course-sidebar button.lesson')).find(b=>b.textContent.includes(${JSON.stringify(item.title)}))`;
    await until(button);
    await evaluate(`(${button}).click()`);
    await waitLesson(item.slug);
    await until(`document.querySelector('.lesson-title-row h1')?.textContent===${JSON.stringify(item.title)}`);
  };
  const waitLesson = (slug) => until(`new URLSearchParams(location.search).get('lesson')===${JSON.stringify(slug)} && document.querySelector('.lesson-title-row h1')`);
  const currentTrack = () => evaluate(`document.querySelector('[aria-label="Учебный трек"]').value`);
  const changeTrack = (value) => evaluate(`(() => {
    const select = document.querySelector('[aria-label="Учебный трек"]');
    select.value = ${JSON.stringify(value)};
    select.dispatchEvent(new Event('change', {bubbles:true}));
  })()`);
  const hidden = () => evaluate(`(() => {
    const answers = Array.from(document.querySelectorAll('.answer-reveal,.lesson-disclosure'));
    return answers.length > 0 && answers.every(d=>!d.open);
  })()`);
  const loadEditor = async () => {
    await until(`typeof window.require==='function' && document.querySelector('.editor-panel textarea')`);
    await evaluate(`new Promise((resolve,reject)=>window.require(['vs/editor/editor.main'],loaded=>{window.__phase8aMonaco=loaded.m||loaded;resolve(true)},reject))`);
  };
  const submit = async (action) => {
    const button = JSON.stringify(`.workspace-actions .${action}-button`);
    const exit = "document.querySelector('.terminal-result-summary span:last-child')?.textContent";
    for (let attempt = 0; attempt < 2; attempt++) {
      await until(`document.querySelector(${button}) && !document.querySelector(${button}).disabled`);
      await click(JSON.parse(button));
      await until(`document.querySelector(${button}).disabled`);
      await until(`!document.querySelector(${button}).disabled && (${exit})?.startsWith('exit ')`);
      if (await evaluate(exit) !== 'exit 124') return;
      console.log(`Python sandbox timed out during ${action}. Repeating after preview settles.`);
      await new Promise((resolve) => setTimeout(resolve, 1000));
    }
    throw new Error(`Python sandbox timed out twice during ${action}`);
  };
  const navigate = (slug = '') => call('Page.navigate', {url: frontendOrigin + '/' + (slug ? '?lesson=' + slug : '')});
  const reloadLesson = async (slug) => {
    const previousDocument = await evaluate('performance.timeOrigin');
    await call('Page.reload');
    await until(`performance.timeOrigin !== ${previousDocument}`);
    await waitLesson(slug);
  };

  const terminalShows = (output) => {
    const parts = Array.isArray(output) ? output : [output];
    const text = "document.querySelector('.terminal-panel')?.innerText";
    return parts.map(part =>
      `(${text})?.replaceAll(String.fromCharCode(10),'').includes(${JSON.stringify(part)})`).join(' && ');
  };

  const terminalCommand = async (command, output, exitCode) => {
    await type('.terminal-command input', command);
    await click('.terminal-command button');
    await until(`document.querySelector('.terminal-result-summary')?.textContent.includes('exit ${exitCode}') && ${terminalShows(output)}`);
  };

  const clearTerminal = async () => {
    await type('.terminal-command input', 'clear');
    await click('.terminal-command button');
    await until(`document.querySelector('.terminal-result-summary')?.textContent===''`);
  };

  const runWithOutput = async (output) => {
    await clearTerminal();
    await submit('run');
    await until(`document.querySelector('.terminal-result-summary')?.textContent.includes('exit 0') && ${terminalShows(output)}`);
  };

  const checkR5Labs = async (allAi, publishedLabs) => {
    for (const lab of publishedLabs) {
      const item = allAi.find(candidate => candidate.slug === lab.slug);
      assert.ok(item, `Missing lesson ${lab.slug}`);
      await selectLesson(item);
      assert.equal(await currentTrack(), 'ai-engineering');
      assert.equal(await hidden(), true);
      const reader = "document.querySelector('.lesson-reader')?.innerText";
      for (const phrase of lab.boundary) {
        await until(`(${reader})?.includes(${JSON.stringify(phrase)})`);
      }
      await loadEditor();
      await evaluate(`(()=>{
        const resizer = document.querySelector('.terminal-resizer');
        const y = resizer.getBoundingClientRect().top;
        resizer.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,clientY:y}));
        window.dispatchEvent(new PointerEvent('pointermove',{clientY:y-250}));
        window.dispatchEvent(new PointerEvent('pointerup'));
      })()`);
      await until(`document.querySelector('.terminal-panel')?.getBoundingClientRect().height>=350`);
      const editor = "window.__phase8aMonaco.editor.getEditors().find(e=>e.getDomNode()?.closest('.editor-panel'))";
      const modelText = `(${editor})?.getModel().getValue()`;
      const path = '/api/lessons/' + lab.slug;
      const initial = await api(path);
      assert.equal(initial.workspace_kind, 'python');
      assert.equal(initial.progress.task_completed, false);
      assert.equal(await evaluate(modelText), initial.files['main.py']);
      const xpBefore = (await api('/api/course')).summary.xp;
      await terminalCommand(lab.command, lab.starterOutput, 0);
      await runWithOutput(lab.starterOutput);
      await submit('check');
      await until(`document.querySelector('.terminal-result-summary .failed')?.textContent.endsWith(' / ${lab.tests} tests')`);
      assert.equal((await api(path)).progress.task_completed, false);
      assert.equal((await api('/api/course')).summary.xp, xpBefore);

      const solution = await readFile(new URL(`../content/${bundleStages.get(lab.slug)}/${lab.slug}/solution/main.py`, import.meta.url), 'utf8');
      await typePython(solution);
      await runWithOutput(lab.solutionOutput);
      await submit('check');
      await until(`document.querySelector('.terminal-result-summary .passed')?.textContent==='${lab.tests} / ${lab.tests} tests'`);
      await until(`document.querySelector('.lesson-title-row .status-pill')?.textContent==='completed'`);
      assert.equal((await api('/api/course')).summary.xp, xpBefore + 20);

      const explanation = `Array.from(document.querySelectorAll('.lesson-disclosure summary'))
        .find(summary=>summary.textContent.trim()==='Показать хороший ответ')`;
      await until(explanation);
      await evaluate(`(${explanation}).click()`);
      await until(`(${explanation}).parentElement.open && (${explanation}).nextElementSibling.innerText.trim().length > 0`);

      const marker = '# R5 saved draft';
      const suffix = (solution.endsWith('\n') ? '' : '\n') + marker;
      const draft = solution + suffix;
      await evaluate(`(()=>{const e=${editor};e.focus();e.setPosition(e.getModel().getFullModelRange().getEndPosition());return true;})()`);
      await call('Input.insertText', {text:suffix});
      await until(`(${modelText})===${JSON.stringify(draft)}`);
      await evaluate(`Array.from(document.querySelectorAll('.workspace-actions button')).find(button=>button.textContent.trim()==='Save').click()`);
      await until(`document.querySelector('.save-status')?.textContent==='Сохранено'`);
      assert.equal((await api(path)).files['main.py'], draft);

      await reloadLesson(lab.slug);
      await loadEditor();
      await until(`(${modelText})===${JSON.stringify(draft)}`);
      await until(`document.querySelector('.lesson-title-row .status-pill')?.textContent==='completed'`);
      const restored = await api(path);
      assert.equal(restored.files['main.py'], draft);
      assert.equal(restored.progress.task_completed, true);
      assert.equal((await api('/api/course')).summary.xp, xpBefore + 20);
      console.log(JSON.stringify({
        r5Lesson:lab.slug, terminal:lab.command, run:true, negativeCheckXp:0, positiveCheck:lab.tests,
        positiveCheckXp:20, draftAfterReload:true, completionAfterReload:true, explanationOpened:true,
      }));
    }
  };

  await navigate(backend);
  await waitLesson(backend);
  assert.equal(await currentTrack(), 'backend');
  const before = await api('/api/course');
  const backendFiles = (await api('/api/lessons/' + backend)).files;
  const allAi = before.ai.modules.flatMap(module => module.lessons);
  assert.equal(allAi.length, curriculum.release_lesson_count);
  assert.deepEqual(
    before.ai.modules.map(module => [module.slug, module.lessons.map(lesson => lesson.slug)]),
    publishedStages.map(stage => [stage.slug, stage.published]),
  );
  assert.deepEqual(
    before.ai.roadmap.map(stage => [stage.slug, stage.planned]),
    stages.map(stage => [stage.slug, stage.planned]),
  );
  const publishedLabs = r5Labs.filter(lab => bundleStages.has(lab.slug));
  await changeTrack('ai-engineering');
  await waitLesson(allAi[0].slug);
  if (r5Only || labSlug !== undefined) {
    const selected = labSlug === undefined ? publishedLabs : publishedLabs.filter(lab => lab.slug === labSlug);
    assert.ok(selected.length, `No browser lab configured for ${labSlug}`);
    await checkR5Labs(allAi, selected);
    return;
  }
  if (allAi[0].slug !== concept) await selectLesson(allAi.find(item => item.slug === concept));
  assert.equal(await currentTrack(), 'ai-engineering');
  assert.equal(await evaluate(`document.querySelector('.course-progress b').textContent`), before.ai.summary.percent + '%');
  assert.equal(await hidden(), true);
  await click('.answer-reveal summary');
  assert.equal(await hidden(), false);
  await click('.lesson-mode-switch button:nth-child(2)');
  assert.equal(await hidden(), true);
  await click('.lesson-mode-switch button:first-child');
  assert.equal(await hidden(), true);
  await type('.lesson-search input', 'identity');
  await until(`document.querySelectorAll('.course-sidebar .lesson-list .lesson').length===0`);
  await type('.lesson-search input', 'Deep Learning');
  await until(`document.querySelectorAll('.course-sidebar .lesson-list .lesson').length===1`);

  await loadEditor();
  const solution = await readFile(new URL('../content/ai-stage-01/ai01-ai-roles-and-boundaries/solution/main.py', import.meta.url), 'utf8');
  await typePython(solution);
  await terminalCommand('pwd', '/workspace', 0);
  await terminalCommand('ls', 'main.py', 0);
  await terminalCommand('python main.py', 'Черновик: llm', 0);
  await terminalCommand('unsupported', 'Разрешены:', 1);
  console.log(JSON.stringify({ terminalCommands: ['pwd', 'ls', 'python main.py'], terminalError: true }));

  await submit('run');
  await until(`document.querySelector('.terminal-panel')?.innerText.includes('Черновик: llm')`);
  await click('.theory-complete-card button');
  await until(`document.querySelector('.theory-complete-card strong')?.textContent==='Урок отмечен'`);
  const after = await api('/api/course');
  assert.equal(after.ai.summary.completed, before.ai.summary.completed + 1);
  assert.equal(after.summary.completed, before.summary.completed);
  assert.equal(after.summary.xp, before.summary.xp + 5);

  await changeTrack('backend');
  await waitLesson(backend);
  assert.deepEqual((await api('/api/lessons/' + backend)).files, backendFiles);
  await changeTrack('ai-engineering');
  await waitLesson(concept);
  assert.equal((await api('/api/lessons/' + concept)).files['main.py'], solution);
  await navigate();
  await waitLesson(concept);
  await size(390, 844, true);
  await until(`document.querySelector('.course-sidebar')?.getBoundingClientRect().right<=0`);
  await click('.mobile-menu');
  await until(`document.querySelector('.course-sidebar')?.getBoundingClientRect().left>=-1`);
  await click('.mobile-sidebar-head button');
  assert.equal(await evaluate(`document.documentElement.scrollWidth<=innerWidth`), true);
  const nextTheme = await evaluate(`document.querySelector('.course-app').classList.contains('dark')`) ? 'light' : 'dark';
  await click('[aria-label="Сменить тему"]');
  await until(`document.querySelector('.course-app.${nextTheme}')`);
  await reloadLesson(concept);
  await until(`document.querySelector('.course-app.${nextTheme}')`);

  await changeTrack('backend');
  await waitLesson(backend);
  await navigate(concept);
  await waitLesson(concept);
  assert.equal(await currentTrack(), 'ai-engineering');
  await size(1720, 1050);
  const graded = allAi.find(item => item.slug === 'ai03-direct-provider-adapter');
  if (graded) {
    // A deep-linked lesson in another AI module must select the right sidebar.
    await selectLesson(graded);
    assert.equal(await hidden(), true);
    await loadEditor();
    await submit('check');
    await until(`document.querySelector('.terminal-result-summary .failed')?.textContent.endsWith(' / 11 tests')`);
    assert.equal((await api('/api/lessons/' + graded.slug)).progress.task_completed, false);
    const gradedSolution = await readFile(new URL('../content/ai-stage-03/ai03-direct-provider-adapter/solution/main.py', import.meta.url), 'utf8');
    await typePython(gradedSolution);
    await submit('run');
    await until(`document.querySelector('.terminal-result-summary')?.textContent.includes('exit 0')`);
    await submit('check');
    await until(`document.querySelector('.terminal-result-summary .passed')?.textContent==='11 / 11 tests'`);
    await until(`document.querySelector('.lesson-title-row .status-pill')?.textContent==='completed'`);
    const result = await api('/api/course');
    assert.equal(result.ai.summary.completed, after.ai.summary.completed + 1);
    assert.equal(result.summary.completed, before.summary.completed);
    assert.equal(result.summary.xp, after.summary.xp + 20);
    await changeTrack('backend');
    await waitLesson(backend);
    await changeTrack('ai-engineering');
    await waitLesson(graded.slug);
    assert.equal((await api('/api/lessons/' + graded.slug)).files['main.py'], gradedSolution);
    await reloadLesson(graded.slug);
    assert.equal((await api('/api/lessons/' + graded.slug)).progress.task_completed, true);
    console.log(JSON.stringify({aiGraded:true, failedCheck:true, passedCheck:11, xp:20, savedFiles:true, completionAfterReload:true}));
  }
  const representativeLab = representativeLabs.find(lab => bundleStages.has(lab.slug));
  if (representativeLab) {
    const stageCounts = publishedStages.map(stage => stage.published.length);
    for (const item of allAi) {
      await selectLesson(item);
      assert.equal(await hidden(), true);
      if (item.slug === 'ai06-pgvector-exact-search') {
        await until(`document.body.innerText.includes('Браузерный Check проверяет только Python oracle')`);
      }
      await click('.lesson-mode-switch button:nth-child(2)');
      assert.equal(await hidden(), true);
      await click('.lesson-mode-switch button:first-child');
    }
    await evaluate(`(() => {
      const create = URL.createObjectURL;
      const anchor = HTMLAnchorElement.prototype.click;
      URL.createObjectURL = blob => {
        window.__exportedNotes = blob.text();
        return create(blob);
      };
      HTMLAnchorElement.prototype.click = function () {
        window.__exportedFile = this.download;
      };
      try {
        Array.from(document.querySelectorAll('button')).find(b=>b.textContent==='Скачать Markdown').click();
      } finally {
        URL.createObjectURL = create;
        HTMLAnchorElement.prototype.click = anchor;
      }
    })()`);
    const last = allAi.at(-1);
    assert.equal(await evaluate('window.__exportedFile'), last.slug + '.md');
    const notes = await evaluate('window.__exportedNotes');
    assert.ok(notes.includes('# ' + last.title));
    assert.ok(notes.includes('Краткий конспект') && notes.includes('Источники'));
    await reloadLesson(last.slug);
    assert.equal(await currentTrack(), 'ai-engineering');
    const apiLab = allAi.find(item => item.slug === representativeLab.slug);
    const totalChecks = representativeLab.tests;
    const stage = bundleStages.get(apiLab.slug);
    if (stage !== 'ai-stage-04') {
      await navigate(backend);
      await waitLesson(backend);
      await navigate(apiLab.slug);
      await waitLesson(apiLab.slug);
      await until(`document.querySelector('.lesson-title-row h1')?.textContent===${JSON.stringify(apiLab.title)}`);
      assert.equal(await currentTrack(), 'ai-engineering');
      assert.equal(await hidden(), true);
    } else {
      await selectLesson(apiLab);
    }
    await loadEditor();
    await submit('check');
    await until(`document.querySelector('.terminal-result-summary .failed')?.textContent.endsWith(' / ${totalChecks} tests')`);
    assert.equal((await api('/api/lessons/' + apiLab.slug)).progress.task_completed, false);
    const apiSolution = await readFile(new URL(`../content/${stage}/${apiLab.slug}/solution/main.py`, import.meta.url), 'utf8');
    await typePython(apiSolution);
    await submit('run');
    await until(`document.querySelector('.terminal-result-summary')?.textContent.includes('exit 0')`);
    await submit('check');
    await until(`document.querySelector('.terminal-result-summary .passed')?.textContent==='${totalChecks} / ${totalChecks} tests'`);
    await reloadLesson(apiLab.slug);
    const savedLab = await api('/api/lessons/' + apiLab.slug);
    assert.equal(savedLab.files['main.py'], apiSolution);
    assert.equal(savedLab.progress.task_completed, true);
    console.log(JSON.stringify({aiLessons:allAi.length, stageCounts, markdownExport:true, notesAfterReload:true, failedCheck:true, passedCheck:totalChecks}));
  }
  if (publishedLabs.length) await checkR5Labs(allAi, publishedLabs);
  console.log(JSON.stringify({aiNavigation:true, trackProgress:true, learnReview:true, monacoRun:true, savedFiles:true, reload:true, mobile390:true, themes:true, deepLink:true}));
}
