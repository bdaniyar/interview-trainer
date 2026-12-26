import { ArrowRight } from 'lucide-react';

import { Experiment } from '../Experiment';
import { checkpointTrace, initialRestart, nodes, questions, restartPlan, sources, stops, type Restart } from './checkpoint';

function Graph({ input, step }: { input: Restart; step: number }) {
  const { saved, live, process, reads, resumed } = checkpointTrace(input)[step];
  const thread = process === 2 && input.source === 'U' ? 'U' : 'T';
  const index = live?.next ? nodes.indexOf(live.next) : live ? nodes.length : -1;
  const blocked = process === 2 && input.source === 'other';
  return (
    <>
      <div className="wf-lane" aria-label="План выполнения" role="group">
        {nodes.map((node, i) => <div key={node} aria-current={i === index ? 'step' : undefined}>
          {i > 0 && <ArrowRight aria-hidden size={14} />}
          <code>{node}</code>
          <span>{i === index ? 'Далее' : i < index ? 'Готово' : '—'}</span>
        </div>)}
      </div>
      <div className="lab-node wf-memory">
        <div className="lab-actions">
          <b>{process ? `Память процесса ${process}` : 'Процесс остановлен'}</b>
          <span>Поисков — {reads}</span>
        </div>
        <code>{live ? `${live.thread} · fact=${live.fact ?? '—'} · draft=${live.draft ?? '—'}` : 'Нет состояния'}</code>
        {resumed && <p>Начало после сбоя — <b>{resumed}</b></p>}
      </div>
      <table className="wf-storage">
        <caption>Хранилище владельца · checkpoint</caption>
        <thead><tr><th>Thread</th><th>fact</th><th>draft</th><th>next</th></tr></thead>
        <tbody>{Object.values(saved).map(row => (
          <tr key={row.thread} data-hit={row.thread === live?.thread}>
            <td><b>{row.thread}</b></td><td>{row.fact ?? '—'}</td><td>{row.draft ?? '—'}</td>
            <td><code>{row.next ?? 'null'}</code></td>
          </tr>
        ))}</tbody>
      </table>
      <p className="wf-chat">{blocked ? 'Чужой процесс не видит чат и снимок.' : <>
        <b>Чат {thread}</b> · {questions[thread]} {saved[thread].next === null && `→ ${saved[thread].draft}`}
      </>}</p>
      <p className="lab-note">Условная остановка и локальный JSON, как в «Открыть пример». Здесь в next один узел или null. В LangGraph это кортеж.</p>
    </>
  );
}

export function Checkpoints() {
  return <Experiment title="Где продолжится граф после сбоя?" initial={initialRestart} plan={restartPlan}
    controls={(input, change) => <div className="lab-fields">
      <label className="lab-field">Остановить T
        <select value={input.stop} onChange={e => change({ ...input, stop: e.target.value as Restart['stop'] })}>
          {Object.entries(stops).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
      </label>
      <label className="lab-field">Второй процесс
        <select value={input.source} onChange={e => change({ ...input, source: e.target.value as Restart['source'] })}>
          {Object.entries(sources).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
      </label>
    </div>}
    scene={(input, step) => <Graph input={input} step={step} />}
  />;
}
