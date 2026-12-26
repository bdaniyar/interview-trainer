import { experiments as python } from './python';
import { experiments as backend } from './backend';
import { experiments as retrieval } from './retrieval';
import { experiments as workflow } from './workflow';

// Only bundled components can run. The slug is a lookup key, never an import
// path or a command, and neither Markdown nor saved code enters the simulation.
const registry = new Map(Object.entries({
  ...python,
  ...backend,
  ...retrieval,
  ...workflow,
}).map(([slug, Activity]) => [slug, <Activity key={slug} />] as const));

export function LessonExperiment({ slug }: { slug: string }) {
  return registry.get(slug) ?? null;
}
