export type Budget = { window: number; reserve: number; history: number; sources: number };
export const margin = 4;
export const required = 7; // Policy (3) and question (4) are never trimmed.

// One conversation. Priority is fixed, so skipping the history still leaves
// the chance to use the source block. Never separate a tool call and its reply.
export function pack({ window, reserve, history, sources }: Budget) {
  const input = window - reserve - margin;
  const available = input - required;
  const keepHistory = available >= history;
  const afterHistory = available - (keepHistory ? history : 0);
  const keepSources = afterHistory >= sources;
  const free = afterHistory - (keepSources ? sources : 0);
  return { input, available, keepHistory, afterHistory, keepSources, free };
}

export type Point = { x: number; y: number };
export type Vectors = { q: Point; d: Point };

export function compare({ q, d }: Vectors) {
  const dot = q.x * d.x + q.y * d.y;
  const determinant = q.x * d.y - q.y * d.x;
  const qLength = Math.hypot(q.x, q.y);
  const dLength = Math.hypot(d.x, d.y);
  const scale = qLength * dLength;
  const cosine = scale ? Math.max(-1, Math.min(1, dot / scale)) : null;
  // atan2 stays well conditioned even for parallel and opposite vectors.
  const angle = scale ? Math.atan2(Math.abs(determinant), dot) * 180 / Math.PI : null;
  return { dot, determinant, qLength, dLength, cosine, angle };
}

export type Passage = { text: string; size: number; overlap: number };
export type Span = { start: number; end: number };

// A single region of the document. Array.from follows Python str offsets,
// including for non-BMP characters. Do not normalize the source.
export function split({ text, size, overlap }: Passage): Span[] {
  if (!Number.isInteger(size) || !Number.isInteger(overlap) || overlap < 0 || overlap >= size) {
    throw new RangeError('Нужно 0 ≤ overlap < size');
  }
  const length = Array.from(text).length;
  const spans: Span[] = [];
  for (let start = 0; start < length; start += size - overlap) {
    const end = Math.min(length, start + size);
    spans.push({ start, end });
    if (end === length) break;
  }
  return spans;
}

export function quote(text: string, { start, end }: Span) {
  return Array.from(text).slice(start, end).join('');
}

export type Rankings = { lexical: string[]; semantic: string[]; k: number };

function positions(ordered: string[]) {
  return new Map([...new Set(ordered)].map((id, index) => [id, index + 1]));
}

export function fuse({ lexical, semantic, k }: Rankings) {
  if (!Number.isInteger(k) || k < 1) throw new RangeError('K должно быть целым и положительным');
  const words = positions(lexical);
  const meaning = positions(semantic);
  const ids = [...new Set([...words.keys(), ...meaning.keys()])];
  return ids.map(id => {
    const first = words.get(id);
    const second = meaning.get(id);
    const score = (first ? 1 / (k + first) : 0) + (second ? 1 / (k + second) : 0);
    return { id, first, second, score };
  }).sort((a, b) => b.score - a.score || a.id.localeCompare(b.id, 'en'));
}
