'use client';

import { useId, useLayoutEffect, useRef, useState, type ReactNode } from 'react';
import { ArrowRight, Check, ChevronDown, Expand, FlaskConical, Play, RotateCcw, X } from 'lucide-react';
import './experiment.css';

export interface Plan {
  question: string;
  options: readonly string[];
  answer: string;
  steps: readonly { title: string; why: string }[];
  tryNext: string;
}

type Change<T> = (next: T) => void;

interface ExperimentProps<T> {
  title: string;
  initial: T;
  controls: (input: T, change: Change<T>) => ReactNode;
  plan: (input: T) => Plan;
  scene: (input: T, step: number, change: Change<T>) => ReactNode;
}

// A scenario describes data and pure frames. Only this shell owns the attempt.
// No editor files, learner progress, arbitrary Markdown, or execution clients.
export function Experiment<T>({ title, initial, controls, plan, scene }: ExperimentProps<T>) {
  const id = useId();
  const dialog = useRef<HTMLDialogElement>(null);
  const expand = useRef<HTMLButtonElement>(null);
  const report = useRef<HTMLDivElement>(null);
  const restoreFocus = useRef(false);
  const [open, setOpen] = useState(false);
  const [wide, setWide] = useState(false);
  const [input, setInput] = useState(initial);
  const [step, setStep] = useState(0);
  const [prediction, setPrediction] = useState<string>();
  const { question, options, answer, steps, tryNext } = plan(input);
  const current = steps[step - 1];
  const finished = step === steps.length;

  useLayoutEffect(() => {
    if (wide) {
      dialog.current?.showModal();
      restoreFocus.current = true;
    } else if (restoreFocus.current) {
      expand.current?.focus();
      restoreFocus.current = false;
    }
  }, [wide]);

  // Run and the last step remove the triggering button. Keep keyboard focus
  // inside the activity, with the explanation in view even in a short pane.
  useLayoutEffect(() => {
    if (finished) report.current?.focus();
  }, [finished]);

  function change(next: T) {
    setInput(next);
    setPrediction(undefined);
    setStep(0);
  }

  const activity = open && (
    <div className="lab-body" id={id}>
      <div className="lab-top">
        <span>Учебная симуляция · без Run, Check и XP</span>
        {wide ? (
          <button type="button" onClick={() => dialog.current?.close()}><X size={16} />Закрыть</button>
        ) : (
          <button type="button" ref={expand} onClick={() => setWide(true)}><Expand size={15} />Развернуть</button>
        )}
      </div>
      <div className="lab-input">{controls(input, change)}</div>
      <div className="lab-scene">{scene(input, step, change)}</div>
      {!current && (
        <fieldset className="lab-predict">
          <legend><span>Твой прогноз</span>{question}</legend>
          <div>
            {options.map(option => (
              <label key={option}>
                <input type="radio" name={id} value={option} checked={prediction === option}
                  onChange={() => setPrediction(option)} />
                <span>{option}</span>
              </label>
            ))}
          </div>
        </fieldset>
      )}
      <div ref={report} tabIndex={-1} role="status" aria-atomic="true" className="lab-report">
        {current && <>
          <div className="lab-progress">
            <b>Шаг {step} из {steps.length}</b>
            {steps.map((_, i) => <i key={i} data-filled={i < step} />)}
          </div>
          <strong>{current.title}</strong>
          <p>{current.why}</p>
          {finished && (
            <div className="lab-result" data-correct={prediction === answer}>
              {prediction === answer ? <b><Check size={16} /> Прогноз совпал</b> : <b>Прогноз не совпал</b>}
              {prediction !== answer && <p>Твой выбор — {prediction}.</p>}
              <p>Результат — {answer}.</p>
            </div>
          )}
        </>}
      </div>
      <div className="lab-toolbar">
        {finished ? (
          <button type="button" className="lab-primary" onClick={() => change(input)}>Повторить</button>
        ) : <>
          <button type="button" className="lab-primary" disabled={!prediction} onClick={() => setStep(step + 1)}>
            Следующий шаг<ArrowRight size={15} />
          </button>
          <button type="button" disabled={!prediction} onClick={() => setStep(steps.length)}>
            <Play size={14} />Выполнить
          </button>
        </>}
        <button type="button" className="lab-reset" onClick={() => change(initial)}>
          <RotateCcw size={14} />Сбросить
        </button>
      </div>
      {finished && <>
        {steps.length > 1 && (
          <details className="lab-trace">
            <summary>Разбор по шагам</summary>
            <ol>{steps.map((frame, i) => <li key={i}><b>{frame.title}</b> {frame.why}</li>)}</ol>
          </details>
        )}
        <p className="lab-try"><strong>Проверь себя</strong> {tryNext}</p>
      </>}
    </div>
  );

  return (
    <section className="experiment" aria-label={title} data-step={step}>
      <button type="button" className="lab-toggle" aria-expanded={open} aria-controls={open ? id : undefined}
        onClick={() => setOpen(!open)}>
        <span className="lab-flask"><FlaskConical size={20} /></span>
        <span><small>Эксперимент</small>{title}</span>
        <ChevronDown size={18} />
      </button>
      {!wide && activity}
      <dialog className="lab-dialog" aria-label={title} ref={dialog} onClose={() => setWide(false)}>
        {wide && <><h2>{title}</h2>{activity}</>}
      </dialog>
    </section>
  );
}

