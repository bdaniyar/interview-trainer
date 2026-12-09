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

## 14B: request-scoped tools and P5 generation adapter

14B is stacked on 14A. The catalog now has 50/72 AI lessons and 41 graded
labs. P1–P5 remain available; the new code reuses P3's service and P5's
existing PostgreSQL retrieval and evidence checks without changing their public APIs.

| Lesson ID (task adds `.practice`) | Workspace | Hidden cases | Negative control |
| --- | --- | ---: | --- |
| `ai-engineering.07.03.langchain-tools-context` | Python Run/Check + local G | 13 | Removed ownership check is rejected |
| `ai-engineering.07.04.langchain-retrieval-adapter` | Python Run/Check + local G/V | 17 | Trusting a stale reference is rejected |

- Executable content validator passed (420 lessons, 109 executable tasks).
  Both new Run/Check exercises passed through the API in a disposable
  SQLite preview with the local runner. Both starters and negative controls
  failed Check as expected; repeated successful Check awarded zero extra XP.
- Isolated LangChain suite: 42 passed (including the original 9).
  Request-scoped read tools call the real P3 service. Malformed model inputs
  produce no protected reads; denied/guessed IDs produce no protected reads
  or writes. Concurrent calls keep each caller's scope.
- P5 adapter: PostgreSQL 17.12 with pgvector 0.8.2 and original schema.
  Same frozen corpus, qrels, scoped retrieval, and synthetic behavior:
  18/18 dev and 12/12 holdout matched expected answer, source allowlist,
  and the direct path's result fields (excluding request ID). Tested replacement,
  deletion and revocation after generation, denied scope, unauthorized content,
  invalid handle and unsupported claim. FTS route also verified on PostgreSQL.
- Original regression suites: 33 P3 tests passed; 23 P4/P5 tests passed in a
  separate PostgreSQL instance. In the hosted shell, explicitly use
  `OTEL_TRACES_SAMPLER=always_on` for the local trace tests so sampling
  doesn't randomly remove expected spans. No live provider or production DB used.
- The two lessons were self-reviewed; independent editorial review, browser
  and platform-level Docker isolation were not verified. These are synthetic
  checks, not evidence of live model quality or universal claim verification.

## 14C: bounded middleware and P6 comparison

14C completes AI7, not R4. Catalog: 52/72 AI lessons, 43 graded AI labs, and six
projects. P6 reuses the existing P1/P3/P5 contracts and isolated G/V lock.

| Lesson ID (task adds `.practice`) | Workspace | Hidden cases | Negative control |
| --- | --- | ---: | --- |
| `ai-engineering.07.05.langchain-middleware-debugging` | Python Run/Check + local G | 11 | Late enforcement of step budget is rejected |
| `ai-engineering.07.06.framework-comparison-review` | Python Run/Check + local G/V | 5 | Suppressing forbidden effects is rejected |

- New exercises passed through the API with disposable SQLite and the local
  runner. Starter and mutant rejected, repeat Check awarded zero extra XP.
- Real `create_agent` calls the scripted chat model and actual P3 read tools,
  with async hooks around both boundaries. The 60-case combined P6 + Profile
  G/V suite passed on PostgreSQL 17.12/pgvector 0.8.2. Three P1 fixtures compare
  the actual streaming adapters; P3 pairs outcomes and recorded reads on the
  same inputs, and the same DB fixtures validate the P5 compatibility path.
  A deliberately retried model fault fails the single-attempt assertion.
- The authenticated actor and domain policy remain out of model-visible args.
  A rejection cannot turn into success from an alternate adapter. The trace
  contains only boundary/outcome and counters. No writes or requests to live
  provider services were performed.
- See [P6](../projects/langchain_comparison/README.md) for local commands, ADR,
  rollback, measured p50/p95 and dependency counts. No independent editorial,
  Docker isolation or browser verification in this phase.

## 14D: bounded read-only workflow core

14D starts AI8 and keeps P7 in progress: 54/72 AI lessons, 45 graded AI labs.

| Lesson ID (task adds `.practice`) | Workspace | Hidden cases | Negative control |
| --- | --- | ---: | --- |
| `ai-engineering.08.01.workflow-versus-agent` | offline Python Run/Check | 10 | A foreign step is accepted by a bad router |
| `ai-engineering.08.02.agent-state-and-stop` | offline Python Run/Check | 13 | A proposal without both reads is accepted by a bad transition |

- Both API Run/Check labs passed with disposable SQLite and the local runner;
  starters and mutants failed, repeat Check awarded no extra XP.
- Thirteen workflow tests passed. Two permitted operation orders led to the
  same observations; unknown tasks, wrong parameters, missing scope, repeated
  action, all four budget categories, cancellation and inert proposal were checked.
- This phase does not implement MCP, durable approvals or any write capability.
  Browser, Docker isolation and independent editorial review remain unverified.

## 14E: actual SDK and local MCP reads

Catalog: 56/72 AI lessons, 47 graded AI labs. P7 remains in progress.

| Lesson ID (task adds `.practice`) | Workspace | Hidden cases | Negative control |
| --- | --- | ---: | --- |
| `ai-engineering.08.03.mcp-protocol-foundations` | Python Run/Check + local G | 4 | Wrong protocol revision accepted |
| `ai-engineering.08.04.mcp-server-client` | Python Run/Check + local G | 13 | Wrong bound caller invokes the transport |

- Both API Run/Check exercises passed on the disposable local runner.
- P7 suite: 26 passed with the pinned MCP 2.3.0 SDK (13 core workflow,
  13 transport cases). Verified in-memory and subprocess stdio with
  discovery, listing and calls; modern and legacy kept separate.
  Covered invalid arguments before scope checks, unknown method/version,
  absent scope, other owner, untrusted metadata, closed transport and
  cancelled read cleanup. See [redacted wire projection](../projects/multi_tool_assistant/README.md).
- No external MCP, HTTP server, payment, real account or booking writes.
  Durable synthetic approval and final evaluation are deferred to 14F.
