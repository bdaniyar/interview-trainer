import { Experiment } from '../Experiment';
import { initialSearch, ragPlan, search, searchModes, type Search } from './rag';

function Evidence({ input, step }: { input: Search; step: number }) {
  const { index, hits, decisions, context, remaining, reply } = search(input);
  const used = input.budget - remaining;
  return (
    <>
      <p><b>Когда закрывается зал 4?</b></p>
      <p className="lab-note">Баллы поиска заданы в примере. Сначала проверяем доступ, затем берём лучшие top-k по убыванию балла.</p>
      <table className="wf-index">
        <caption>Индекс · записи о зале 4</caption>
        <thead><tr>
          <th>ID</th><th>Поле и текст</th><th>Балл</th><th>{step ? 'Ранг' : 'Байт'}</th>
        </tr></thead>
        <tbody>{index.map(row => {
          const rank = hits.indexOf(row);
          return <tr key={row.id} data-hit={step > 0 && rank >= 0}>
            <td><b>{row.id}</b></td>
            <td>{row.allowed ? <>
              <span className="wf-label">{{ closing: 'Закрытие', room: 'Номер', floor: 'Этаж' }[row.field]}</span>
              <span>{row.text}</span>
            </> : 'Нет доступа'}</td>
            <td>{row.allowed ? row.score : '—'}</td>
            <td>{!row.allowed ? '—' : !step ? row.size : rank >= 0 ? `№${rank + 1}` : 'Вне'}</td>
          </tr>;
        })}</tbody>
      </table>
      <p className="lab-note">Как в «Открыть пример», считаем только байты текста в UTF-8. Метки полей, вопрос, ссылки и ответ учтены отдельно.</p>
      {step >= 2 && <div className="lab-node wf-context">
        <div className="lab-actions"><b>Контекст</b> {used} из {input.budget} байт</div>
        {input.budget > 0 && <div className="wf-budget" aria-hidden="true">
          {context.map(row => <b key={row.id} style={{ flex: row.size }}>{row.id}</b>)}
          {remaining > 0 && <span style={{ flex: remaining }}>·</span>}
        </div>}
        {decisions.map(row => <div className="wf-decision" key={row.id}>
          <code>[{row.id}] {row.text}</code>
          <span>{row.size} Б · {row.fits ? 'включён' : 'пропуск'}</span>
        </div>)}
      </div>}
      {step === 3 && <div className="wf-outcome">
        <b>{reply ?? 'Нет данных о времени'}</b>
        <span>Вызовов локального шаблона — {Number(!!reply)}</span>
      </div>}
      <p className="lab-note">Только шаблон с источником. Запросов к LLM нет.</p>
    </>
  );
}

export function Rag() {
  return <Experiment title="Дойдёт ли факт до ответа?" initial={initialSearch} plan={ragPlan}
    controls={(input, change) => <>
      <label className="lab-field">Условия поиска
        <select value={input.mode} onChange={e => change({ ...input, mode: e.target.value as Search['mode'] })}>
          {Object.entries(searchModes).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
        </select>
      </label>
      <div className="lab-fields wf-sliders">
        <label className="lab-field">top-k · {input.k}
          <input aria-label="top-k" type="range" min={1} max={3} value={input.k}
            onChange={e => change({ ...input, k: e.target.valueAsNumber })} />
        </label>
        <label className="lab-field">Лимит текста · {input.budget} Б
          <input aria-label="Лимит текста" type="range" min={0} max={16} value={input.budget}
            onChange={e => change({ ...input, budget: e.target.valueAsNumber })} />
        </label>
      </div>
    </>}
    scene={(input, step) => <Evidence input={input} step={step} />}
  />;
}
