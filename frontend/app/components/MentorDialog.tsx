'use client';

import { Bot, Send, X } from 'lucide-react';
import { useEffect, useRef, useState, type FormEvent } from 'react';

import { api } from '../api';
import type { MentorContext, MentorQuestion, MentorTurn } from '../mentor';

interface Props {
  slug: string;
  title: string;
  open: boolean;
  onClose: () => void;
  context: MentorContext;
}

const statusText = { passed: 'пройден', failed: 'не пройден', timeout: 'время истекло' };
const questionLimit = 1500;
const codeLimit = 6000;
const turnLimit = 800;
const historySize = 4;

export function MentorDialog({ slug, title, open, onClose, context }: Props) {
  const [turns, setTurns] = useState<MentorTurn[]>([]);
  const [question, setQuestion] = useState('');
  const [waiting, setWaiting] = useState(false);
  const [error, setError] = useState('');
  const [shared, setShared] = useState(false);
  const pending = useRef<AbortController | null>(null);
  const input = useRef<HTMLTextAreaElement>(null);
  const log = useRef<HTMLDivElement>(null);

  // The owning workspace unmounts on navigation, even while the next lesson loads.
  useEffect(() => () => { pending.current?.abort(); }, []);
  useEffect(() => { if (open) input.current?.focus(); }, [open]);
  useEffect(() => {
    const list = log.current;
    if (list) list.scrollTop = (list.lastElementChild as HTMLElement | null)?.offsetTop ?? 0;
  }, [open, turns]);

  if (!open) return null;
  const { editor, check, checkLabel = 'Check', stale } = context;
  const codeSize = editor ? Array.from(editor.code).length : 0;
  const canShareCode = editor?.code.trim() && codeSize <= codeLimit;
  const checkText = check ? statusText[check.status]
    + (check.tests_total ? ` · ${check.tests_passed}/${check.tests_total}` : '')
    + (stale ? ' · код изменён' : '') : 'нет результата';

  async function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending.current || !question.trim()) return;
    const form = event.currentTarget;
    const options = new FormData(form);
    const payload: MentorQuestion = {
      lesson_slug: slug,
      question: question.trim(),
      history: turns.map(({ role, content }) => ({ role, content: Array.from(content).slice(0, turnLimit).join('') })),
    };
    if (options.has('code') && editor && canShareCode) payload.code = editor.code;
    if (options.has('check') && check) payload.check = check;
    if (payload.code || payload.check) setShared(true);
    // Consent is per send. No snapshot, filename, test detail or raw result enters history.
    form.reset();
    const controller = new AbortController();
    pending.current = controller;
    setWaiting(true);
    setError('');
    try {
      const { answer } = await api.mentor(payload, controller.signal);
      if (controller.signal.aborted) return;
      const pair: MentorTurn[] = [
        { role: 'user', content: payload.question },
        { role: 'assistant', content: answer },
      ];
      setTurns(current => [...current, ...pair].slice(-historySize));
      setQuestion('');
    } catch (err) {
      if (controller.signal.aborted) return;
      setError(err instanceof Error && !(err instanceof TypeError) && !err.message.startsWith('HTTP ')
        ? err.message : 'Нет связи с ментором. Проверь подключение к Pythoria.');
    } finally {
      pending.current = null;
      if (!controller.signal.aborted) setWaiting(false);
    }
  }

  return (
    <aside id="mentor-dialog" role="dialog" aria-labelledby="mentor-heading" className="mentor-card"
      onKeyDown={event => { if (event.key === 'Escape') onClose(); }}>
      <header>
        <Bot size={17} aria-hidden /><h2 id="mentor-heading">AI-ментор</h2>
        <button type="button" aria-label="Закрыть ментора" onClick={onClose}><X size={17} /></button>
      </header>
      <p className="mentor-topic">{title}</p>
      {turns.length > 0 && <div className="mentor-messages" role="log" aria-label="Последние реплики" ref={log}>
        {turns.map(({ role, content }, index) => (
          <div key={index} className={`mentor-message ${role}`}>
            <b>{role === 'user' ? 'Ты' : 'Ментор'}</b>
            <p>{content}</p>
          </div>
        ))}
      </div>}
      <form onSubmit={send}>
        <div className="mentor-input">
          <label htmlFor="mentor-question">Твой вопрос</label>
          <span>{question.length} / {questionLimit}</span>
        </div>
        <textarea ref={input} id="mentor-question" value={question} maxLength={questionLimit}
          rows={3} placeholder="Что пока непонятно?" disabled={waiting}
          onChange={event => setQuestion(event.target.value)} />
        <div className="mentor-attachments">
          <label key={editor?.label}>
            <input type="checkbox" name="code" disabled={waiting || !canShareCode} />
            <span>Код{editor ? ` · ${editor.label}` : ' · нет редактора'}
              {codeSize > codeLimit ? ' · больше 6000 символов' : editor && !canShareCode ? ' · пусто' : ''}</span>
          </label>
          <label key={checkLabel + checkText}>
            <input type="checkbox" name="check" disabled={waiting || !check} />
            <span>Последний {checkLabel} · {checkText}</span>
          </label>
        </div>
        <p className="mentor-privacy">
          В OpenAI уйдут вопрос, название, цель и краткое условие урока, до двух последних пар
          реплик (до 800 символов каждая). Галочки действуют один раз.
          API платный. Не вставляй секреты. Отозвать отправленное нельзя.
        </p>
        {shared && <p className="mentor-shared">Предыдущие реплики могут ссылаться на вложения даже без галочек.</p>}
        {error && <p role="alert">{error}</p>}
        {waiting && <p role="status">Ментор готовит ответ…</p>}
        <footer>
          {(turns.length > 0 || shared) && (
            <button type="button" className="mentor-clear" disabled={waiting} onClick={event => {
              event.currentTarget.form?.reset();
              setTurns([]); setShared(false); setError(''); setQuestion('');
              input.current?.focus();
            }}>Очистить диалог</button>
          )}
          <button type="submit" className="primary-button" disabled={waiting || !question.trim()}>
            <Send size={14} aria-hidden /> Отправить
          </button>
        </footer>
      </form>
    </aside>
  );
}
