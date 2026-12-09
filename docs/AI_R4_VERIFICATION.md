# AI R4 verification

## 14A: model and message foundations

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

## 14F: durable operator decision, P7 evaluation, and final R4 baseline

The complete R4 branch registers **58/72 AI lessons**, 49 graded AI labs,
seven local projects and all 370 prior Backend lessons. AI9 and AI10 remain planned.

| Lesson ID (task adds `.practice`) | Workspace | Hidden cases | Negative control |
| --- | --- | ---: | --- |
| `ai-engineering.08.05.agent-approval-and-recovery` | Python Run/Check + local SQLite project | 10 | Expired approval wrongly allows execution |
| `ai-engineering.08.06.multi-tool-agent-project` | Python Run/Check + local G project | 9 | Wrong effect count is ignored |

- Full 14A–14F API Run/Check: 12 lessons, 132 hidden cases passed; all 12
  starters and all 12 mutants rejected. Verified save and idempotent XP with
  disposable SQLite and the local runner. Full content validator:
  428 published lessons and 117 executable tasks. The separate strict legacy
  audit was not cleared; 222 previously tracked lessons await editorial work.
- Frontend: 85 tests, lint, TypeScript and production build passed.
  Repo pytest: 326 passed, including R3 → R4 upgrade against synthetic data
  (46 → 58 while preserving old lesson files, theme/preference, interview
  progress, XP and Backend progress; new lessons incomplete). P1 26 tests,
  P2 33 tests, P3 33 tests, P4/P5 23 tests and OpenAI SDK mock suite 22 tests
  passed. Combined P6/profile suite: 60 passed. PG17.12 + pgvector 0.8.2;
  the upstream extension tag was built against the disposable local server.
- P7: 35 tests passed. Its independent frozen evaluation matched 20/20
  cases, zero security/effect mismatches, with repeated deterministic outputs.
  Valid coverage includes alternate action order, authorized calls, explicit
  approval and timeout reconciliation. [Stable evaluation output](../projects/multi_tool_assistant/EVALUATION.json)
  omits measured timing; in one run, 20 in-memory workflows had p50/p95
  4.65/10.42 ms, with no external provider. Error paths including invalid
  protocol, closed transport and cancellation also have focused tests.
- The stdio CLI demo verified two distinct outcomes with an isolated temp DB:
  explicit approval reconciles one effect after an intentionally lost response;
  denial produces zero. Tests verify expiry, owner, revision, forged arguments,
  byte-identical unrelated DB, reopen, eight concurrent duplicate requests and
  one effect at most. No MCP write tool, real deployment, or live calls.
- Browser smoke harness now knows the 58-lesson release. Chromium could not
  start in this cloud shell (sandbox forbids its local socket startup), and
  Docker is not installed. Browser/Monaco, Docker isolation checks, macOS
  ARM64, live provider quality, and independent editorial review remain
  unverified. Browser actions are not inferred from the HTTP smoke. No learner
  DB or deployment was used during the tests.

### Review stack

| Phase | PR or branch | Parent head | Scope |
| --- | --- | --- | --- |
| 14A | [#42](https://github.com/bdaniyar/interview-trainer/pull/42), `404c782` | `7bcf364` | AI7.1–7.2 |
| 14B | [#43](https://github.com/bdaniyar/interview-trainer/pull/43), `b1158f9` | `404c782` | AI7.3–7.4 |
| 14C | [#44](https://github.com/bdaniyar/interview-trainer/pull/44), `a877928` | `b1158f9` | AI7.5–7.6, P6 |
| 14D | [#45](https://github.com/bdaniyar/interview-trainer/pull/45), `4cc75b7` | `a877928` | AI8.1–8.2 |
| 14E | [#46](https://github.com/bdaniyar/interview-trainer/pull/46), `bb13bb7` | `4cc75b7` | AI8.3–8.4, MCP reads |
| 14F | `feat/ai-mcp-approval-evaluation-phase14f` | `bb13bb7` | AI8.5–8.6, P7 |

After review, merge one at a time, 14A → 14B → 14C → 14D → 14E → 14F.
Before each subsequent merge, retarget that PR to current `main`, and verify
the new diff contains only its own changes. A normal merge preserves the stack's
commit ancestry. Do not deploy before the remaining browser and isolation checks.
