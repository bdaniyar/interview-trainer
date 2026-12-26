import { Experiment, type Plan } from '../Experiment';
import { margin, pack, required, type Budget } from './model';
import { Range } from './Range';

const initial = { window: 24, reserve: 8, history: 6, sources: 3 };

function plan(value: Budget): Plan {
  const { window, reserve, history, sources } = value;
  const { input, available, keepHistory, afterHistory, keepSources, free } = pack(value);
  const options = ['Оба блока', 'Только история', 'Только источники', 'Ни один', 'Ошибка бюджета'];
  const steps = [{
    title: 'Место на вход',
    why: `Из окна вычитаем резерв ответа и запас. Получается ${window} − ${reserve} − ${margin} = ${input}.`,
  }];
  if (available < 0) {
    steps.push({
      title: 'Запрос остановлен',
      why: input < 0 ? 'Уже резерв и запас превышают размер окна. Отбрасывание истории не поможет.'
        : `Правила и вопрос требуют ${required}. Не хватает ${-available}. Нельзя молча удалить обязательный блок.`,
    });
  } else {
    steps.push({
      title: 'Правила и вопрос',
      why: `Эти данные обязательны. На необязательные блоки остаётся ${input} − ${required} = ${available}.`,
    }, {
      title: 'Сначала история',
      why: keepHistory ? `Вызов и результат занимают ${history}. Берём оба сообщения, остаётся ${afterHistory}.`
        : `Нужно ${history}, доступно ${available}. Пропускаем пару целиком и продолжаем отбор.`,
    }, {
      title: 'Теперь источники',
      why: `На источники доступно ${afterHistory}. Блок весом ${sources} ${keepSources ? 'входит' : 'не входит'}. Свободно ещё ${free}.`,
    });
  }
  return {
    question: 'Что из истории и источников войдёт в запрос?',
    options,
    answer: available < 0 ? options[4] : keepHistory
      ? (keepSources ? options[0] : options[1]) : (keepSources ? options[2] : options[3]),
    steps,
    tryNext: available < 0 ? 'Оставь место ровно под обязательные сообщения. Можно ли отправить запрос?'
      : 'Измени размер окна на один токен у границы, где помещается история. Что произойдёт с источниками?',
  };
}

function Allocation({ value, step }: { value: Budget; step: number }) {
  const { window, reserve, history, sources } = value;
  const { input, available, keepHistory, keepSources } = pack(value);
  const halted = step >= 2 && available < 0;
  const blocks = [
    { name: 'Резерв ответа', size: reserve, at: 1, fits: input >= 0, kind: 'reserve' },
    { name: 'Запас', size: margin, at: 1, fits: input >= 0, kind: 'margin' },
    { name: 'Правила и вопрос', size: required, at: 2, fits: available >= 0, kind: 'required' },
    { name: `История (2 + ${history - 2})`, size: history, at: 3, fits: keepHistory, kind: 'history' },
    { name: 'Источники', size: sources, at: 4, fits: keepSources, kind: 'sources' },
  ];
  const selected = blocks.filter(block => block.at <= step && block.fits);
  const used = selected.reduce((sum, block) => sum + block.size, 0);
  return (
    <div className="retrieval-budget">
      <div className="retrieval-budget-title">
        <b>Окно · {window}</b>
        {halted ? <strong>Стоп</strong> : step > 0 && <span>{input < 0 ? 'Переполнение' : `Свободно ${window - used}`}</span>}
      </div>
      <div className="retrieval-track" aria-hidden="true">
        {selected.map(block => (
          <i key={block.kind} data-kind={block.kind} style={{ width: `${100 * block.size / window}%` }} />
        ))}
      </div>
      {blocks.map(block => (
        <div key={block.kind} className="retrieval-block">
          <i aria-hidden="true" data-kind={block.kind} />
          <span>{block.name}</span>
          <b>{block.size}</b>
          <span data-fits={block.at <= step ? block.fits : undefined}>
            {block.at > step ? (halted ? 'Стоп' : '—') : block.fits ? 'В окне' : block.at <= 2 ? 'Ошибка' : 'Пропуск'}
          </span>
        </div>
      ))}
    </div>
  );
}

export function ContextWindow() {
  return (
    <Experiment title="Что поместится в контекст?" initial={initial} plan={plan}
      controls={(value, change) => <>
        <div className="retrieval-fields">
          <Range label="Окно" min={12} max={40} value={value.window} change={window => change({ ...value, window })} />
          <Range label="Резерв ответа" min={0} max={12} value={value.reserve} change={reserve => change({ ...value, reserve })} />
          <Range label="История" min={3} max={12} value={value.history} change={history => change({ ...value, history })} />
          <Range label="Источники" min={1} max={12} value={value.sources} change={sources => change({ ...value, sources })} />
        </div>
        <p className="lab-note">Веса заданы в учебных токенах без токенизатора. После обязательной части берём
          сначала историю (вызов и ответ вместе), затем блок источников. Если блок велик, пробуем следующий.</p>
      </>}
      scene={(value, step) => <Allocation value={value} step={step} />}
    />
  );
}
