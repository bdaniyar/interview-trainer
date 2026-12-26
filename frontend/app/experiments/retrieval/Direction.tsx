import { useRef, type KeyboardEvent, type PointerEvent } from 'react';
import { Experiment, type Plan } from '../Experiment';
import { compare, type Point, type Vectors } from './model';
import { Range } from './Range';

const initial = { q: { x: 2, y: 0 }, d: { x: 0, y: 3 } };
const keys = ['q', 'd'] as const;
const limit = 6;
const edge = 8;
const positions = Array.from({ length: 2 * limit + 1 }, (_, i) => i - limit);
const round = (n: number) => Number(n.toFixed(3));
const clamp = (n: number) => Math.min(limit, Math.max(-limit, Math.round(n)));
const display = ({ x, y }: Point) => `(${x}, ${y})`;

function plan({ q, d }: Vectors): Plan {
  const { dot, qLength, dLength, cosine, angle } = compare({ q, d });
  const options = ['Больше нуля', 'Ноль', 'Меньше нуля', 'Не определён'];
  return {
    question: 'Каким будет косинус угла между q и d?',
    options,
    answer: cosine === null ? options[3] : dot === 0 ? options[1] : dot > 0 ? options[0] : options[2],
    steps: [{
      title: 'Скалярное произведение',
      why: `dot = ${q.x} × ${d.x} + ${q.y} × ${d.y} = ${dot}. Длины q и d равны ${round(qLength)} и ${round(dLength)} с округлением.`,
    }, {
      title: 'Сравнение направлений',
      why: cosine === null || angle === null
        ? 'У нулевого вектора нет направления. Его скалярное произведение равно нулю, но разделить на нулевую длину нельзя. В Check такой вход отклоняется.'
        : `Делим dot на произведение длин. Получаем cosine ≈ ${round(cosine)}. Меньший угол между лучами ≈ ${round(angle)}°. Округляем только для показа.`,
    }],
    tryNext: cosine === null
      ? 'Сравни (2, 0) с (0, 3). Почему нулевое произведение теперь допускает вычисление косинуса?'
      : 'При q = (2, 0) сравни d = (6, 0) и d = (3, 0). Что меняется при сокращении длины вдвое?',
  };
}

function Angle({ q, d }: Vectors) {
  const { angle, determinant, qLength, dLength } = compare({ q, d });
  if (!angle) return null;
  const radius = Math.min(1.6, qLength * .75, dLength * .75);
  const start = [q.x / qLength * radius, -q.y / qLength * radius];
  const end = [d.x / dLength * radius, -d.y / dLength * radius];
  return (
    <path d={`M0 0 L${start.join(' ')} A${radius} ${radius} 0 0 ${determinant < 0 ? 1 : 0} ${end.join(' ')} Z`}
      fill="var(--lab-warm)" fillOpacity=".22" stroke="var(--lab-warm)" strokeWidth=".09" />
  );
}

function Arrow({ x, y }: Point) {
  const length = Math.hypot(x, y);
  const rotation = Math.atan2(-y, x) * 180 / Math.PI;
  return (
    <g transform={`rotate(${rotation})`}>
      <line x2={length} stroke="currentColor" strokeWidth=".15" />
      {length > 1.5 && <path transform={`translate(${length - .8} 0)`} d="M-.54 -.29 L.06 0 L-.54 .29Z" fill="currentColor" />}
    </g>
  );
}

const moves: Record<string, Point> = {
  ArrowUp: { x: 0, y: 1 }, ArrowDown: { x: 0, y: -1 },
  ArrowLeft: { x: -1, y: 0 }, ArrowRight: { x: 1, y: 0 },
};

function Plane({ value, step, change }: { value: Vectors; step: number; change: (next: Vectors) => void }) {
  const { dot, cosine, angle } = compare(value);
  const qHandle = useRef<HTMLButtonElement>(null);
  const dHandle = useRef<HTMLButtonElement>(null);

  function move(key: keyof Vectors, x: number, y: number) {
    const next = { x: clamp(x), y: clamp(y) };
    if (value[key].x !== next.x || value[key].y !== next.y) change({ ...value, [key]: next });
  }

  function pointerPosition(event: PointerEvent<HTMLButtonElement>) {
    const box = event.currentTarget.parentElement!.getBoundingClientRect();
    const x = (event.clientX - box.left) / box.width;
    const y = (event.clientY - box.top) / box.height;
    return { x: edge * (2 * x - 1), y: edge * (1 - 2 * y) };
  }

  function capture(event: PointerEvent<HTMLButtonElement>) {
    if (event.button !== 0) return;
    // Transparent touch targets can overlap. Pick once in grid coordinates
    // before dragging, keeping the split targets for exactly coincident tips.
    event.preventDefault();
    const { x, y } = pointerPosition(event);
    const distance = (p: Point) => Math.hypot(x - p.x, y - p.y);
    const difference = distance(value.q) - distance(value.d);
    const handle = difference === 0 ? event.currentTarget : (difference < 0 ? qHandle : dHandle).current!;
    handle.setPointerCapture(event.pointerId);
    handle.focus({ preventScroll: true });
  }

  function drag(event: PointerEvent<HTMLButtonElement>, key: keyof Vectors) {
    if (!event.currentTarget.hasPointerCapture(event.pointerId)) return;
    const { x, y } = pointerPosition(event);
    move(key, x, y);
  }

  function nudge(event: KeyboardEvent, key: keyof Vectors) {
    const by = moves[event.key];
    if (!by) return;
    event.preventDefault();
    move(key, value[key].x + by.x, value[key].y + by.y);
  }

  const separation = Math.max(Math.abs(value.q.x - value.d.x), Math.abs(value.q.y - value.d.y));
  const coincident = separation === 0;
  return (
    <>
      <div className="retrieval-plane" data-coincident={coincident} data-adjacent={separation === 1}>
        <svg viewBox={`${-edge} ${-edge} ${2 * edge} ${2 * edge}`} aria-hidden="true">
          {positions.map(n => (
            <path key={n} stroke={n === 0 ? 'var(--text-2)' : 'var(--lab-rule)'} strokeWidth={n === 0 ? '.07' : '.04'}
              d={`M-6.5 ${n}H6.5 M${n} -6.5V6.5`} />
          ))}
          <g fontSize=".8" fill="var(--text-2)" textAnchor="middle">
            <text x="7.2" y="-.7">x</text><text x=".7" y="-7">y</text>
            <text x="-3" y="7.5">−3</text><text x="3" y="7.5">3</text>
            <text x="-7.2" y="-2.8">3</text><text x="-7.2" y="3.25">−3</text>
          </g>
          {step >= 2 && <Angle {...value} />}
          {keys.map(key => <g key={key} data-vector={key}><Arrow {...value[key]} /></g>)}
          <circle r=".16" fill="var(--text)" />
        </svg>
        {keys.map(key => (
          <button type="button" key={key} data-vector={key} ref={key === 'q' ? qHandle : dHandle}
            aria-label={`Вектор ${key} ${display(value[key])}. Двигай стрелками`}
            style={{ left: `${50 + value[key].x * 50 / edge}%`, top: `${50 - value[key].y * 50 / edge}%` }}
            onKeyDown={event => nudge(event, key)}
            onPointerDown={capture}
            onPointerMove={event => drag(event, key)}>
            <span>{key}</span>
          </button>
        ))}
      </div>
      <div className="retrieval-coordinates">
        {keys.map(key => <b key={key} data-vector={key}>{key} = {display(value[key])}</b>)}
      </div>
      {coincident && <p className="lab-note">Оба вектора заканчиваются в одной точке между метками q и d.</p>}
      {step > 0 && <div className="retrieval-metrics">
        <span>dot product <b>{dot}</b></span>
        <span>Угол <b>{step < 2 ? '…' : angle === null ? 'нет' : `${round(angle)}°`}</b></span>
        <span>cosine <b>{step < 2 ? '…' : cosine === null ? 'нет' : round(cosine)}</b></span>
      </div>}
    </>
  );
}

export function Direction() {
  return (
    <Experiment title="Длина и направление векторов" initial={initial} plan={plan}
      controls={(value, change) => <>
        <p className="lab-note">Перетащи концы векторов запроса q и документа d или двигай их стрелками.
          Одна клетка равна единице.</p>
        <div className="lab-actions retrieval-presets">
          <span>При q = (2, 0)</span>
          {[6, -3, 0].map(x => <button type="button" key={x} onClick={() => change({ q: initial.q, d: { x, y: 0 } })}>
            d = ({x}, 0)
          </button>)}
        </div>
        <details className="retrieval-edit">
          <summary>Задать координаты</summary>
          <div className="retrieval-fields">
            {keys.flatMap(key => (['x', 'y'] as const).map(axis => (
              <Range key={key + axis} label={`${key} · ${axis}`} min={-limit} max={limit} value={value[key][axis]}
                change={n => change({ ...value, [key]: { ...value[key], [axis]: n } })} />
            )))}
          </div>
        </details>
      </>}
      scene={(value, step, change) => <Plane value={value} step={step} change={change} />}
    />
  );
}
