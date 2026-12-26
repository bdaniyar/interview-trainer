import { ArrowUpToLine } from 'lucide-react';
import { Experiment, type Plan } from '../Experiment';
import { fuse, type Rankings } from './model';
import { Range } from './Range';

const initial = { lexical: ['A', 'B'], semantic: ['C', 'B'], k: 2 };
const extended = { lexical: ['A', 'D', 'F', 'B'], semantic: ['C', 'E', 'B'] };
const documents: Record<string, string> = {
  A: 'Код X17',
  B: 'Возврат X17',
  C: 'Сдать билет',
  D: 'Цена X17',
  E: 'Отмена',
  F: 'Обмен X17',
};

function plan(value: Rankings): Plan {
  const rows = fuse(value);
  const winner = rows[0];
  const tied = rows.filter(row => row.score === winner.score).length > 1;
  return {
    question: 'Какой документ окажется первым? При равенстве выбираем по алфавиту.',
    options: rows.map(row => row.id).sort(),
    answer: winner.id,
    steps: [{
      title: 'Точный код',
      why: `Первая ветка находит X17. У документа ${value.lexical[0]} первое место даёт 1/(${value.k} + 1). У отсутствующих вклад равен нулю.`,
    }, {
      title: 'Близость по смыслу',
      why: '«Сдать билет» близко к «вернуть», хотя точного кода в заголовке нет. В этой ветке ранги снова начинаются с 1.',
    }, {
      title: 'Складываем вклады за места',
      why: `Первым стал ${winner.id} с суммой ${winner.score.toFixed(4)}. ` +
        (tied ? 'У нескольких лидеров одинаковая сумма. Порядок определили по ID.'
          : 'Сравниваем суммы до округления. Чем больше K, тем меньше относительное преимущество первого места.'),
    }],
    tryNext: 'В исходном порядке расширенной выдачи сравни K = 1 и K = 2. Когда два низких места обгонят одно первое?',
  };
}

function Branch({ name, ids, change }: { name: string; ids: string[]; change: (ids: string[]) => void }) {
  return (
    <div className="retrieval-branch">
      <b>{name}</b>
      {ids.map((id, index) => (
        <button type="button" key={id}
          aria-label={`${index ? 'Поднять ' : ''}${id} · ${documents[id]} · ${name} · место ${index + 1}`}
          aria-disabled={!index}
          onClick={() => {
            if (index) change([id, ...ids.filter(item => item !== id)]);
          }}>
          <span>{index + 1}</span><strong>{id}</strong> {documents[id]}
          {index > 0 && <ArrowUpToLine size={14} />}
        </button>
      ))}
    </div>
  );
}

const term = (k: number, rank?: number) => rank ? `1/${k + rank}` : '0';

function Contributions({ value, step }: { value: Rankings; step: number }) {
  if (!step) return <p className="lab-note">Вклад за место равен 1 / (K + место).
    Если документ найден обеими ветками, складываем оба вклада.</p>;
  const rows = fuse(value);
  const ordered = step < 3 ? [...rows].sort((a, b) => a.id.localeCompare(b.id)) : rows;
  return (
    <table className="retrieval-contributions">
      <thead>
        <tr><th scope="col">ID</th><th scope="col">Код</th><th scope="col">Смысл</th><th scope="col">RRF</th></tr>
      </thead>
      <tbody>
        {ordered.map(({ id, first, second, score }) => (
          <tr key={id}>
            <th scope="row">{id}</th>
            <td>{term(value.k, first)}</td>
            <td>{step >= 2 ? term(value.k, second) : '…'}</td>
            <td>
              {step < 3 ? '…' : <>
                <b>{score.toFixed(4)}</b>
                <i aria-hidden="true" style={{ width: `${100 * score / rows[0].score}%` }} />
              </>}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function Fusion() {
  return (
    <Experiment title="Как объединить две выдачи?" initial={initial} plan={plan}
      controls={(value, change) => <>
        <p className="lab-note">Запрос «Как вернуть билет X17?». Списки учебные. Нажми на документ, чтобы
          поднять его на первое место в своей ветке.</p>
        <div className="retrieval-branches">
          <Branch name="По коду" ids={value.lexical} change={lexical => change({ ...value, lexical })} />
          <Branch name="По смыслу" ids={value.semantic} change={semantic => change({ ...value, semantic })} />
        </div>
        <div className="retrieval-fusion-tools">
          <Range label="K" min={1} max={60} value={value.k} change={k => change({ ...value, k })} />
          <button type="button" onClick={() => change({
            ...(value.lexical.length === 2 ? extended : initial), k: value.k,
          })}>
            {value.lexical.length === 2 ? 'Расширить выдачу' : 'Короткая выдача'}
          </button>
        </div>
      </>}
      scene={(value, step) => <Contributions value={value} step={step} />}
    />
  );
}
