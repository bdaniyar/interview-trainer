# P6: LangChain Refactoring Comparison

This local project compares the same typed application contracts with and without
LangChain. No provider keys, server deployment, writing tools, or GPU.

```sh
# From the root of interview-trainer:
uv venv --python 3.12 .venv-langchain
uv pip sync --python .venv-langchain/bin/python --require-hashes tools/langchain_verify/requirements.txt
.venv-langchain/bin/python -m pytest -o addopts='' -q projects/langchain_comparison/tests tools/langchain_verify
.venv-langchain/bin/python -m projects.langchain_comparison.benchmark
```

For real P5 integration, set up the disposable PostgreSQL instance per
[Profile G/V](../../tools/langchain_verify/README.md) and supply
`LANGCHAIN_TEST_PG_DSN`; without it the PostgreSQL cases skip explicitly.

| Layer | Plain path | LangChain path | Shared invariant |
| --- | --- | --- | --- |
| P1 model/stream | existing ScriptedProvider | LangChainProvider over a BaseChatModel | typed result, delta order, handling of usage |
| P3 tool read | same Tools service, direct route | create_agent, Bounds middleware and request-scoped tools | allowed results, no writes and no protected reads on denial |
| P5 answer | existing scripted generator | LangChain message/strict result adapter | same retrieval, source lifecycle and supported citations |

The deterministic model does not choose a general strategy: its supplied fixture
makes a tool call, then either stops or repeats for a negative case. The direct
and framework paths see the same tool inputs and domain rules. The shared
workflow tests assert status, payload, original repository read counts, zero
writes, deadline, call/step/output budgets and cancellation. A deliberate
double retry fails the expected single-attempt check.

## Architecture and tradeoff

`trusted request → budget → model → scoped tool → P3 service → result`.
The model can neither set the caller nor access a write tool. On the P5 path, the
model never queries the database; P5 retrieves excerpts first and rechecks
original source versions/permissions afterwards. The workflow trace contains
only phase and a safe outcome, not raw arguments, document text, or secrets.
The local framework fixture is isolated from the product Runner. LangGraph is
transitive; this project does not introduce graph persistence or checkpoints.

## ADR: keep direct as the default

Direct remains the existing P1/P3/P5 path. It uses fewer boundaries and remains
easier to debug for these fixed workflows. Keep LangChain as an optional profile
for middleware experiments and future integration scenarios. Roll back by
selecting the direct path; there is no learner data migration.

In one Linux x86-64 run (Python 3.12.16, LangChain 1.5.2), 60 valid read requests
per path after five warmups had p50/p95 of **0.071/0.084 ms direct** and
**5.763/7.919 ms LangChain**. This includes construction of the graph and fresh
synthetic service per request; no network or real model time is included.
The existing P3/P5 locks have 26 unique names in union; the optional G/V lock
lists 48 names, 27 not in that union. These environments are not a strict
superset comparison: the isolated lock omits some web-serving packages.

Sources: [Agents](https://docs.langchain.com/oss/python/langchain/agents) and
[custom middleware](https://docs.langchain.com/oss/python/langchain/middleware/custom)
(model/tool hooks, checked 2026-12-08); see Profile G/V for exact locked versions.
No claim is made about provider latency, live answer quality, or production load.

**Defense task:** Add one bounded read-only observation. Preserve both paths'
public behavior, add a negative permission case with an actual read spy, and
explain how to disable the change without touching stored data.
