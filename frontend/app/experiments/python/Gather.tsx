import { Experiment } from '../Experiment';
import { gatherPlan, jobs, seconds, services, timeline, type Delays } from './model';

type Interval = ReturnType<typeof timeline>['sequential'][number];

function Lanes({ title, intervals, time, scale }: {
  title: string; intervals: Interval[]; time: number; scale: number;
}) {
  const finish = Math.max(...intervals.map(t => t.end));
  return <div className="py-lanes">
    <div className="py-clock"><b>{title}</b>{time >= finish && <strong>≈ {seconds(finish)}</strong>}</div>
    {intervals.map(({ job, start, end }) => {
      const started = time >= start;
      const done = time >= end;
      const stop = Math.min(time, end);
      const status = !started ? 'ещё не запущена' : done ? 'завершена' : 'ожидание';
      const span = started ? `${seconds(start)} – ${seconds(stop)}` : '';
      return <div key={job} className="py-lane" role="img" aria-label={`${job} · ${services[job]}, ${status} ${span}`}>
        <b>{job}</b>
        <span className="py-rail">
          {started && <span className="py-span" data-job={job} style={{
            left: `${100 * start / scale}%`, width: `${100 * (stop - start) / scale}%`,
          }} />}
          <span className="py-now" style={{ left: `${100 * time / scale}%` }} />
        </span>
        <span>{!started ? '—' : done ? `✓ ${seconds(end)}` : 'ждём'}</span>
      </div>;
    })}
  </div>;
}

function Schedule({ delays, step }: { delays: Delays; step: number }) {
  const { events, sequential, concurrent, results, longest, sum } = timeline(delays);
  const time = events[step - 1]?.time;
  const done = events.slice(0, step).filter(event => event.done.length);
  return <>
    <p className="lab-note">
      Три независимых запроса. Сравни три <code>await</code> подряд и <code>await gather(A, B, C)</code>.
      Каждый запрос возвращает свою букву.
    </p>
    {step > 0 && <>
      <div className="py-chart lab-node">
        <div className="py-clock lab-note"><span>Общая шкала 0–{seconds(sum)}</span><b>t = {seconds(time)}</b></div>
        <Lanes title="Три await подряд" time={time} scale={sum} intervals={sequential} />
        <Lanes title="asyncio.gather" time={time} scale={sum} intervals={concurrent} />
      </div>
      <div className="py-clock"><span>Финиш в gather</span>
        <b>{done.map(event => event.done.join(' + ')).join(' → ') || '—'}</b>
      </div>
      <div className="py-clock"><span>Результат gather</span>
        {time >= longest ? <code>{`['${results.join("', '")}']`}</code> : <span>ждём</span>}
      </div>
      {events.some(event => event.done.length > 1) && <p className="lab-note">
        Знак «+» объединяет равные задержки. Порядок финиша при равенстве не гарантирован.
      </p>}
      <p className="lab-note">Здесь перекрывается ожидание I/O. Python-код выполняется по очереди в одном потоке. Затраты на планирование опущены.</p>
    </>}
  </>;
}

export function Gather() {
  return <Experiment<Delays> title="Сколько ждать три ответа?"
    initial={{ A: 4, B: 2, C: 3 }} plan={gatherPlan}
    controls={(input, change) => <div className="py-delays">
      {jobs.map(job => <label key={job}>
        <span><b>{job}</b> {services[job]}</span>
        <input type="range" min="1" max="10" step="1" value={input[job]}
          aria-label={services[job]} aria-valuetext={seconds(input[job])}
          onChange={e => change({ ...input, [job]: Number(e.target.value) })} />
        <strong>{seconds(input[job])}</strong>
      </label>)}
    </div>}
    scene={(input, step) => <Schedule delays={input} step={step} />}
  />;
}
