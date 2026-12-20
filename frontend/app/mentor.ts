import type { ReactNode } from 'react';

export interface MentorTurn {
  role: 'user' | 'assistant';
  content: string;
}

export interface MentorCheck {
  status: 'passed' | 'failed' | 'timeout';
  tests_passed?: number;
  tests_total?: number;
}

export interface MentorQuestion {
  lesson_slug: string;
  question: string;
  history: MentorTurn[];
  code?: string;
  check?: MentorCheck;
}

export interface MentorContext {
  editor?: { label: string; code: string };
  check?: MentorCheck;
  checkLabel?: string;
  stale?: boolean;
}

export type MentorSlot = (context?: MentorContext) => ReactNode;

// Intentionally accept only the common, structured portion of both Check contracts.
interface CheckSource {
  passed?: boolean;
  timed_out?: boolean;
  tests_passed?: number;
  tests_total?: number;
}

export function summarizeCheck(result?: CheckSource | null): MentorCheck | undefined {
  if (!result || (typeof result.passed !== 'boolean' && result.timed_out !== true)) return;
  const summary: MentorCheck = {
    status: result.timed_out === true ? 'timeout' : result.passed ? 'passed' : 'failed',
  };
  const { tests_passed: passed, tests_total: total } = result;
  if (passed !== undefined && total !== undefined && Number.isInteger(passed) && Number.isInteger(total)
    && total > 0 && total <= 10_000 && passed >= 0 && passed <= total
    && (summary.status !== 'passed' || passed === total)) {
    summary.tests_passed = passed;
    summary.tests_total = total;
  }
  return summary;
}
