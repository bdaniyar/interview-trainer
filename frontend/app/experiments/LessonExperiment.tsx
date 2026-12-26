import type { ComponentType } from 'react';
import { experiments as python } from './python';

// Only bundled components can run. The slug is a lookup key, never an import
// path or a command, and neither Markdown nor saved code enters the simulation.
const registry = new Map<string, ComponentType>(Object.entries({
  ...python,
}));

export function LessonExperiment({ slug }: { slug: string }) {
  const Activity = registry.get(slug);
  return Activity ? <Activity key={slug} /> : null;
}

