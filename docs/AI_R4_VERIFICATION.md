# AI R4 verification: 14A in progress

Base: `7bcf364f2a617c56b059f4cdb68d621bdc9106c3`. This branch delivers only 14A;
it does not complete AI7, AI8, P6, or P7. The catalog contains 48/72 AI lessons
and 39 graded AI labs, with existing 370 Backend lessons preserved.

| Lesson ID (task adds `.practice`) | Workspace | Hidden cases | Negative control |
| --- | --- | ---: | --- |
| `ai-engineering.07.01.langchain-version-map` | Python Run/Check + local G | 11 | Removed application-owned checks is rejected |
| `ai-engineering.07.02.langchain-models-messages` | Python Run/Check + local G | 16 | Ignoring refusal is rejected |

- Content validation: 418 published lessons, 107 executable tasks.
- Repo pytest: 325 passed. Frontend: 85 passed; ESLint, `tsc --noEmit` and production build passed.
- Both new exercises were verified via backend `/api/run` and `/api/check`
  on loopback, with a disposable SQLite file and the local runner, using only
  repository-authored test inputs. Starter and mutant were rejected, solutions
  passed, saved files survived reread, and a repeated check awarded no XP.
  This was not the Docker isolation test. No production storage was used.
- [Profile G](../tools/langchain_verify/README.md): Python 3.12.16 / Linux x86-64,
  LangChain 1.5.2 and langchain-core 1.9.2; nine tests passed against real
  classes/models/messages with scripted responses. Verified metadata, ordered
  streamed Unicode, refusal/incomplete, unrecognized blocks, timeout,
  cancellation, safe failures, one invocation, stream close, and no socket access.
- Lessons were self-reviewed against the repository gate and cited primary
  docs. Independent editorial review, browser/Monaco, local Docker sandbox
  smoke, macOS ARM64, and live provider quality were not verified in 14A.
