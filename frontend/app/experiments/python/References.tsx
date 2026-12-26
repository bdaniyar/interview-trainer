import { Experiment } from '../Experiment';
import {
  append, bindings, callCode, callState, copyPlan, copyState, defaultPlan, list,
  type CopyInput, type DefaultInput,
} from './model';

function Arrows({ sources, targets }: { sources: number; targets: number }) {
  // Rows are 40px high. Join two incoming links only when their object is shared.
  const lines = sources === 1 ? ['M2 40 H20'] : targets === 1
    ? ['M2 20 C12 20 9 34 20 34', 'M2 60 C12 60 9 46 20 46']
    : ['M2 20 H20', 'M2 60 H20'];
  return <svg viewBox="0 0 24 80" preserveAspectRatio="none" className="py-arrows" aria-hidden>
    {lines.map(line => <path key={line} d={`${line} l-4 -4 m4 4 l-4 4`} />)}
  </svg>;
}

function Items({ items }: { items: Array<number | number[]> }) {
  return <span className="py-box">[{items.map((value, i) =>
    <span key={i}>{i > 0 && ','}{typeof value !== 'number'
      ? <b className="py-pointer">●</b> : value > 3 ? <b className="py-added">{value}</b> : value}</span>
  )}]</span>;
}

function Lists({ input, step }: { input: CopyInput; step: number }) {
  const { a, b } = copyState(input, step);
  const names = b ? ['a', 'b'] : ['a'];
  const outer = b && a !== b ? [a, b] : [a];
  const inner = b && a[0] !== b[0] ? [a[0], b[0]] : [a[0]];
  const description = `a = ${list(a)}.` + (b
    ? ` b = ${list(b)}. ${a === b ? 'Внешний список общий' : 'Внешние списки разные'}. ${a[0] === b[0] ? 'Вложенный список общий' : 'Вложенные списки разные'}.`
    : ' Имя b ещё не задано.');
  return <>
    <div className="lab-actions"><b>В начале</b><code>a = [[1, 2], 3]</code></div>
    <div className="py-diagram" role="img" aria-label={description}>
      <div className="py-labels"><span>Имя</span><span>Список</span><span>Элемент [0]</span></div>
      <div className="py-links" data-double={!!b}>
        <div>{names.map(name => <b className="py-name" key={name}>{name}</b>)}</div>
        <Arrows sources={names.length} targets={outer.length} />
        <div>{outer.map((items, i) => <Items key={i} items={items} />)}</div>
        <Arrows sources={outer.length} targets={inner.length} />
        <div>{inner.map((items, i) => <Items key={i} items={items} />)}</div>
      </div>
    </div>
    <p className="lab-note"><b className="py-pointer">●</b> обозначает ссылку на вложенный список.</p>
    {b && <div className="py-identities">
      <code>a is b → {a === b ? 'True' : 'False'}</code>
      <code>a[0] is b[0] → {a[0] === b[0] ? 'True' : 'False'}</code>
    </div>}
    {b && step > 1 && <div className="lab-actions">
      <b>Теперь</b><code>a = {list(a)}</code><code>b = {list(b)}</code>
    </div>}
  </>;
}

export function Copying() {
  return <Experiment<CopyInput> title="Какие списки изменит append?"
    initial={{ binding: 'shallow', first: 'outer', second: 'inner' }} plan={copyPlan}
    controls={(input, change) => <div className="lab-fields py-copy-controls">
      <label className="lab-field">Связать b
        <select value={input.binding} onChange={e => change({ ...input, binding: e.target.value as CopyInput['binding'] })}>
          {Object.entries(bindings).map(([key, code]) => <option key={key} value={key}>{code}</option>)}
        </select>
      </label>
      <label className="lab-field">Изменить список
        <select value={input.first} onChange={e => change({ ...input, first: e.target.value as CopyInput['first'] })}>
          <option value="outer">{append('outer', 4)}</option>
          <option value="inner">{append('inner', 4)}</option>
        </select>
      </label>
      <label className="lab-field">Ещё один append
        <select value={input.second} onChange={e => change({ ...input, second: e.target.value as CopyInput['second'] })}>
          <option value="skip">Пропустить</option>
          <option value="outer">{append('outer', 5)}</option>
          <option value="inner">{append('inner', 5)}</option>
        </select>
      </label>
    </div>}
    scene={(input, step) => <Lists input={input} step={step} />}
  />;
}

function Calls({ input, step }: { input: DefaultInput; step: number }) {
  const { records, objects } = callState(input, step);
  const useNone = input.bucket === 'None';
  return <>
    <div className="lab-node py-function">
      <code>{`def add(x, bucket=${input.bucket}):\n` +
        (useNone ? '    if bucket is None:\n        bucket = []\n' : '') +
        '    bucket.append(x)\n    return bucket'}</code>
    </div>
    {step > 0 && <p className="lab-note">Функция хранит по умолчанию <b>{useNone ? 'None' : 'ссылку на список №1'}</b>.</p>}
    <table className="py-history" aria-label="Вызовы add и снимки результатов">
      <thead><tr><th>Вызов</th><th>Список</th><th>При возврате</th></tr></thead>
      <tbody>{Array.from({ length: input.calls }, (_, i) => {
        const record = records[i];
        return <tr key={i} aria-current={step === i + 2 ? 'step' : undefined}>
          <td><code>{callCode(input, i)}</code></td>
          <td>{record ? <b className="py-pointer">№{record.ref}</b> : '—'}</td>
          <td>{record ? <code>{list(record.printed)}</code> : '—'}</td>
        </tr>;
      })}</tbody>
    </table>
    {objects.length > 0 && <>
      <div className="lab-actions py-live"><b>Сейчас</b>
        {objects.map((items, i) => <span key={i}>
          <b className="py-pointer">№{i + 1}</b> <code>{list(items)}</code>
        </span>)}
      </div>
      {records.length >= 2 && <p className="lab-note">
        <code>a is b → {records[0].current === records[1].current ? 'True' : 'False'}</code>
        {records[0].current.length > 1 && ' · Через a видно и более поздние добавления.'}
      </p>}
    </>}
  </>;
}

export function Defaults() {
  return <Experiment<DefaultInput> title="Что запомнит первый список?"
    initial={{ bucket: '[]', calls: 3, explicit: false }} plan={defaultPlan}
    controls={(input, change) => <>
      <div className="lab-fields py-default-controls">
        <label className="lab-field">Значение bucket
          <select value={input.bucket} onChange={e => change({ ...input, bucket: e.target.value as DefaultInput['bucket'] })}>
            <option>[]</option><option>None</option>
          </select>
        </label>
        <label className="lab-field">Вызовы
          <select value={input.calls} onChange={e => change({ ...input, calls: Number(e.target.value) })}>
            <option>2</option><option>3</option><option>4</option>
          </select>
        </label>
      </div>
      <label className="lab-actions py-explicit">
        <input type="checkbox" checked={input.explicit} onChange={e => change({ ...input, explicit: e.target.checked })} />
        <span>Передать [] во второй вызов</span>
      </label>
    </>}
    scene={(input, step) => <Calls input={input} step={step} />}
  />;
}
