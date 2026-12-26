import { useState } from 'react';
import { Experiment, type Plan } from '../Experiment';
import { quote, split, type Passage, type Span } from './model';
import { Range } from './Range';

const initial = { text: 'зал в 10', size: 5, overlap: 2 };
const bounds = ({ start, end }: Span) => `[${start}, ${end})`;

function plan(value: Passage): Plan {
  const spans = split(value);
  const count = spans.length;
  const options = ['0', '1', '2', '3–5', '6 и больше'];
  const steps = [];
  if (count > 0) {
    steps.push({
      title: 'Начинаем с нуля',
      why: `Первый фрагмент занимает ${bounds(spans[0])}. Правая граница указывает на позицию за последним взятым символом.`,
    });
  }
  if (count > 1) {
    steps.push({
      title: 'Сдвигаем окно',
      why: `Шаг равен ${value.size} − ${value.overlap} = ${spans[1].start}. Получаем ${bounds(spans[1])}. ` +
        (value.overlap ? `Повторяем позиции ${bounds({ start: spans[1].start, end: spans[0].end })}.`
          : 'Второе окно начинается сразу после первого. Повтора нет.'),
    });
  }
  steps.push({
    title: `Всего фрагментов — ${count}`,
    why: count ? 'Останавливаемся, как только достигнут конец строки. Для восстановления цитаты бери границы и именно ту версию текста, которую нарезал.'
      : 'В пустой строке нет материала для цитаты. Даже один пустой фрагмент здесь был бы ошибкой.',
  });
  return {
    question: 'Сколько фрагментов получится из строки?',
    options,
    answer: options[count < 3 ? count : count < 6 ? 3 : 4],
    steps,
    tryNext: 'Сравни «а🌍б» и «а1б» при размере 2 и перекрытии 1. Сдвинется ли последняя буква в индексах Python?',
  };
}

function Characters({ text, active, previous }: { text: string; active?: Span; previous?: Span }) {
  const belongs = (span: Span | undefined, i: number) => span && span.start <= i && i < span.end;
  return (
    <div className="retrieval-cells" aria-hidden="true">
      {Array.from(text, (char, i) => {
        const before = belongs(previous, i);
        const current = belongs(active, i);
        const kind = current && before ? 'both' : current ? 'current' : before ? 'previous' : undefined;
        return (
          <div key={i} data-span={kind}>
            <small>{i}</small><b>{char === ' ' ? '␣' : char}</b>
          </div>
        );
      })}
    </div>
  );
}

function Selection({ text, spans, finished }: { text: string; spans: Span[]; finished: boolean }) {
  const [index, setIndex] = useState(Math.min(1, spans.length - 1));
  const active = spans[index];
  const previous = spans[index - 1];
  const repeated = previous && previous.end > active.start;
  return (
    <div className="retrieval-slices">
      {finished && (
        <label className="lab-field">
          Восстановить цитату
          <select value={index} onChange={event => setIndex(Number(event.target.value))}>
            {spans.map((span, i) => (
              <option key={span.start} value={i}>{i + 1} из {spans.length} · {bounds(span)}</option>
            ))}
          </select>
        </label>
      )}
      <Characters text={text} active={active} previous={previous} />
      <div className="retrieval-legend">
        {previous && <span data-span="previous">Прошлый {bounds(previous)}</span>}
        <span data-span="current">Текущий {bounds(active)}</span>
        {repeated && <span data-span="both">В обоих {bounds({ start: active.start, end: previous.end })}</span>}
      </div>
      <div className="lab-node" aria-live="polite">
        <code>source[{active.start}:{active.end}]</code>
        <b className="retrieval-quote">«{quote(text, active)}»</b>
      </div>
    </div>
  );
}

function Slices({ value, step }: { value: Passage; step: number }) {
  const spans = split(value);
  if (!spans.length) return <p className="lab-note">Исходная строка пуста.</p>;
  if (!step) return <Characters text={value.text} />;
  const finished = step > Math.min(2, spans.length);
  return <Selection key={step} text={value.text} spans={finished ? spans : spans.slice(0, step)} finished={finished} />;
}

export function Chunks() {
  return (
    <Experiment title="Где начинается цитата?" initial={initial} plan={plan}
      controls={(value, change) => <>
        <label className="lab-field">
          Текст · до 24 кодовых точек
          <input aria-label="Текст" type="text" value={value.text} onChange={event => {
            const text = Array.from(event.target.value).slice(0, 24).join('');
            change({ ...value, text });
          }} />
        </label>
        <div className="retrieval-fields">
          <Range label="Размер фрагмента" min={1} max={12} value={value.size}
            change={size => change({ ...value, size, overlap: Math.min(value.overlap, size - 1) })} />
          <Range label="Перекрытие" min={0} max={value.size - 1} value={value.overlap}
            change={overlap => change({ ...value, overlap })} />
        </div>
        <p className="lab-note">Один участок документа. Индексы считаем как в Python str.
          Знак ␣ обозначает пробел. Перекрытие всегда меньше размера окна.</p>
      </>}
      scene={(value, step) => <Slices value={value} step={step} />}
    />
  );
}
