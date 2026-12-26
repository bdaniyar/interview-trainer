import { Check, Plus } from 'lucide-react';
import { Experiment } from '../Experiment';
import { joinFilter, joinPlan, joinRows, orders, statuses, users, type JoinInput } from './join';
import { bookingPlan, bookingTrace, rooms, type BookingInput } from './booking';
import { retryPlan, retryTrace, type RetryInput } from './retry';
import './styles.css';

function JoinScene({ input, step }: { input: JoinInput; step: number }) {
  return (
    <div className="bk-join">
      <code className="bk-query">
        users u LEFT JOIN orders o<br />ON o.user_id = u.id<br />
        <strong>{joinFilter(input)}</strong>
      </code>
      {!step ? (
        <div className="bk-relations">
          <table>
            <caption>users</caption>
            <thead><tr><th>id</th></tr></thead>
            <tbody>
              {users(input).map(id => (
                <tr key={id}><td>{id === 5 ? <strong>5</strong> : id}</td></tr>
              ))}
            </tbody>
          </table>
          <table>
            <caption>orders</caption>
            <thead><tr><th>id</th><th>user_id</th><th>status</th></tr></thead>
            <tbody>
              {orders.map(order => (
                <tr key={order.id}><td>{order.id}</td><td>{order.user}</td><td>{order.status}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <table className="bk-output">
          <caption>{['', 'Пары по id', 'После LEFT JOIN', 'Строки результата'][step]}</caption>
          <thead><tr><th>user_id</th><th>order_id</th><th>o.status</th></tr></thead>
          <tbody>
            {joinRows(input, step).map(({ user, order, status }) => (
              <tr key={user + '/' + order}>
                <td>{user}</td>
                <td>{order ?? <span className="bk-null">NULL</span>}</td>
                <td>{status ?? <span className="bk-null">NULL</span>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

function LeftJoin() {
  return (
    <Experiment<JoinInput>
      title="Кто останется после LEFT JOIN?"
      initial={{ placement: 'on', status: 'paid', extra: false }}
      controls={(input, change) => (
        <>
          <div className="lab-fields bk-short-fields">
            <label className="lab-field">
              Где фильтровать
              <select value={input.placement} onChange={e => change({ ...input, placement: e.target.value as JoinInput['placement'] })}>
                <option value="on">ON</option>
                <option value="where">WHERE</option>
                <option value="or">WHERE с OR</option>
              </select>
            </label>
            <label className="lab-field">
              Статус заказа
              <select value={input.status} onChange={e => change({ ...input, status: e.target.value as JoinInput['status'] })}>
                {statuses.map(status => <option key={status}>{status}</option>)}
              </select>
            </label>
          </div>
          <button type="button" className="bk-toggle" aria-pressed={input.extra}
            onClick={() => change({ ...input, extra: !input.extra })}>
            {input.extra ? <Check size={15} /> : <Plus size={15} />}Добавить покупателя 5 без заказов
          </button>
        </>
      )}
      plan={joinPlan}
      scene={(input, step) => <JoinScene input={input} step={step} />}
    />
  );
}

function BookingScene({ input, step }: { input: BookingInput; step: number }) {
  const frames = bookingTrace(input);
  return (
    <div className="bk-booking">
      <div className="bk-path">
        <code>Booking(room=301)</code>
        <span className="lab-note">Новая таблица, sequence с 1 · PostgreSQL · READ COMMITTED</span>
      </div>
      {!step ? (
        <ol className="bk-sequence" aria-label="Действия сессии A">
          {frames.map(({ action }) => (
            <li key={action}><code>{action === 'UPDATE' ? 'UPDATE room → 302' : action}</code></li>
          ))}
        </ol>
      ) : (
        <table aria-label="История брони">
          <thead>
            <tr><th>Шаг A<br />SQL</th><th>Объект<br />id · room</th><th aria-label="Комната в базе по данным A">БД A</th><th aria-label="Список комнат у B">У B</th></tr>
          </thead>
          <tbody>
            {frames.slice(0, step).map(({ action, sql, id, room, row, reader, state }, i) => (
              <tr key={action} aria-current={step === i + 1 ? 'step' : undefined}>
                <th scope="row">{action === 'UPDATE' ? 'text()' : action}
                  {sql.map(op => <code key={op}>{op}</code>)}
                  {!sql.length && <span className="lab-note">без SQL</span>}
                </th>
                <td>{state === 'expired' ? <span lang="en">expired</span> : <>{id ?? 'None'} · {room}</>}</td>
                <td>{row === null ? 'нет' : <span className={row !== room && room !== null ? 'bk-changed' : ''}>{row}</span>}</td>
                <td><code>{rooms(reader)}</code></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <div className="lab-note">A меняет бронь. B каждый раз читает список комнат через другое соединение.</div>
    </div>
  );
}

function Booking() {
  return (
    <Experiment<BookingInput>
      title="Когда бронь увидит другая сессия?"
      initial={{ afterAdd: 'refresh', finish: 'commit' }}
      controls={(input, change) => (
        <div className="lab-fields bk-booking-controls">
          <label className="lab-field">
            После add
            <select value={input.afterAdd} onChange={e => change({ ...input, afterAdd: e.target.value as BookingInput['afterAdd'] })}>
              <option value="none">Без других действий</option>
              <option value="flush">Только flush</option>
              <option value="update">flush → UPDATE</option>
              <option value="refresh">flush → UPDATE → refresh</option>
            </select>
          </label>
          <label className="lab-field">
            Завершение в A
            <select value={input.finish} onChange={e => change({ ...input, finish: e.target.value as BookingInput['finish'] })}>
              <option>commit</option><option>rollback</option>
            </select>
          </label>
        </div>
      )}
      plan={bookingPlan}
      scene={(input, step) => <BookingScene input={input} step={step} />}
    />
  );
}

function RetryScene({ input, step }: { input: RetryInput; step: number }) {
  const { attempts, jobs, effects } = retryTrace(input);
  const visibleJobs = step >= 3 ? jobs : jobs.slice(0, step > 0 ? 1 : 0);
  const finished = step === 4;
  return (
    <div className="bk-retry">
      <table>
        <caption>POST /jobs · сумма 1² + … + n²</caption>
        <thead><tr><th>Ключ · n</th><th>API</th><th>Клиент</th></tr></thead>
        <tbody>
          {attempts.map(({ status, job, client }, i) => (
            <tr key={i} aria-current={(i === 0 ? step === 1 || step === 2 : step === 3) ? 'step' : undefined}>
              <th scope="row"><span className="lab-note">{i === 0 ? 'Первый' : 'Повтор'}</span>{i === 0 ? 'k4 · 4' : `${input.key} · ${input.n}`}</th>
              <td>{step >= (i === 0 ? 1 : 3) ? <code>{status}{job && ` · J${job}`}</code> : '—'}</td>
              <td>
                {step === 1 && i === 0 ? 'ждёт' : step < i + 2 ? '—'
                  : client ?? <span className="bk-null">ответ потерян</span>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="bk-ledger" aria-label="Записи в базе" role="group">
        <div className="bk-ledger-row">
          <strong>jobs · {visibleJobs.length}</strong>
          <strong>effects · {finished ? effects.length : 0}</strong>
        </div>
        {visibleJobs.map(job => (
          <div className="bk-ledger-row" key={job.id}>
            <span>J{job.id} · {job.key} · n={job.n}</span>
            <span>{finished ? `Сумма ${effects[job.id - 1].sum}` : 'В очереди'}</span>
          </div>
        ))}
      </div>
      <div className="lab-note">Ключ передаётся в Idempotency-Key. Первый ответ уходит после COMMIT.</div>
    </div>
  );
}

function Retry() {
  return (
    <Experiment<RetryInput>
      title="Что создаст повторный POST?"
      initial={{ key: 'k4', n: 4, lost: true }}
      controls={(input, change) => (
        <>
          <div className="lab-fields bk-short-fields">
            <label className="lab-field">
              Ключ повтора
              <select value={input.key} onChange={e => change({ ...input, key: e.target.value as RetryInput['key'] })}>
                <option value="k4">k4 · тот же</option><option value="k5">k5 · новый</option>
              </select>
            </label>
            <label className="lab-field">
              n при повторе
              <select value={input.n} onChange={e => change({ ...input, n: e.target.value === '4' ? 4 : 5 })}>
                <option>4</option><option>5</option>
              </select>
            </label>
          </div>
          <button type="button" className="bk-toggle" aria-pressed={input.lost}
            onClick={() => change({ ...input, lost: !input.lost })}>
            {input.lost && <Check size={15} />}Потерять первый ответ
          </button>
        </>
      )}
      plan={retryPlan}
      scene={(input, step) => <RetryScene input={input} step={step} />}
    />
  );
}

export const experiments = {
  's10-left-join': LeftJoin,
  's16-add-flush-commit-and-refresh': Booking,
  's20-idempotency': Retry,
};
