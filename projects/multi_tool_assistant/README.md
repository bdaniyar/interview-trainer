# P7: Multi-tool Assistant + MCP

After [AI8](../../docs/AI_TRACK.md), run the real local MCP transport and trace a fictitious booking through a read, a proposal and a separate operator decision. The offline core is read-only. A fixed router or a finite scripted
planner supplies actions. A single executor checks the trusted request, scope
and exact arguments, calls synthetic read services, and produces a terminal
result. The planner can neither call a write function nor grant permissions.
A proposal is inert until the separate local operator explicitly approves.

Run the commands from the repository root with Python 3.12 and uv.

```sh
uv venv --python 3.12 .venv-mcp
uv pip sync --python .venv-mcp/bin/python --require-hashes projects/multi_tool_assistant/requirements.txt
.venv-mcp/bin/python -m pytest -o addopts='' -q projects/multi_tool_assistant/tests
```

The state is request-local. Steps, tool calls, output bytes and overall deadline
are enforced independently. A repeated observation stops before another read.
A miss, invalid transition, or exhausted budget emits a reason and no partial
observations. Cancellation propagates to the caller and closes in-flight work.
The trace records safe boundary labels and outcomes, not note content, IDs or secrets.
The fixed fixture permissions and stored notes are not real accounts or data.

## MCP 2.3.0, revision 2026-07-28

The host invokes only `search_notes` and `get_booking_summary`. It creates
one synthetic actor per in-memory server instance, or chooses that actor by
the stdio child process's local CLI alias. The actor cannot be supplied via
RPC arguments or metadata. The middleware validates raw args before SDK
conversion; the service still enforces scope and ownership. No HTTP listener,
OAuth, arbitrary access or write tool is exposed. This is a local educational
identity boundary, not production authentication.

The subprocess smoke spawns the first-party Python module, validates line-wise
JSON-RPC and waits for child exit. Stdout is reserved for wire data.
The integration suite covers a genuine `Client(MCPServer(...))` setup and
`Client(StdioServerParameters(...))`, plus raw stdio exchange. See
`tests/test_mcp_transport.py`.

Redacted projection from the observed 2.3.0 stdio smoke, with IDs preserved:

| Request ID | Method | Observed response |
| --- | --- | --- |
| 1 | server/discover | result includes `supportedVersions`, `capabilities`, `_meta` |
| 2 | tools/list (unsupported revision test) | error -32022 |
| 3 | tools/call (wrong schema test) | error -32602 |
| 4 | unknown method (negative test) | error -32601 |
| 5 | tools/list | result includes `tools`, `_meta` |
| 6 | tools/call | result includes `structuredContent`, `content`, `isError`, `_meta` |

The modern probe is `server/discover`. The envelope includes
`io.modelcontextprotocol/protocolVersion` and the observed SDK-mandatory
`io.modelcontextprotocol/clientCapabilities` (empty in this smoke).
A separate legacy test observes `initialize`, not `server/discover`.
The application adapter accepts only the modern revision.

Sources, checked 2026-12-08:
[versioning](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning),
[client](https://py.sdk.modelcontextprotocol.io/client/),
[SDK protocol versions](https://py.sdk.modelcontextprotocol.io/protocol-versions/),
[release 2.3.0](https://pypi.org/project/mcp/2.3.0/).

## Synthetic approval and recovery

```sh
.venv-mcp/bin/python -m projects.multi_tool_assistant.demo
.venv-mcp/bin/python -m projects.multi_tool_assistant.evaluate
```

The first command proposes a cancellation of fictitious booking **42** after
real stdio tool reads. Type `approve` to approve in the local CLI, any other
input to deny. After approval it simulates a response lost after local commit
and proves the outcome by reopening the SQLite effect store. It creates its
own temporary file; it does not accept database paths or use a real user.

```mermaid
sequenceDiagram
    participant Host as Local host / bounded executor
    participant MCP as Read-only MCP server
    participant Op as Human operator CLI
    participant DB as Disposable SQLite lab
    Host->>MCP: discover / authorized read calls
    MCP-->>Host: typed read results
    Host-->>Op: inert proposal
    Op->>DB: approve exact proposal
    Op->>DB: execute with current scope / version check
    Note over DB: Commit fixture change + effect + consumed approval together
    Op->>DB: reconcile the recorded effect if reply lost
```

**Trust model.** No caller, scope, or approval is accepted from model output.
Only the trusted host selects a fixture identity. No real credentials flow
to MCP and the server exposes no writes. Scope, owner, version, normalized
arguments, expiry and proposal ID bind the separate operator decision.
Conditional state and a unique effect record prevent duplicates across
concurrent attempts. The write and effect share one SQLite transaction.
Reconciliation safely reads a committed result; it does not blindly retry.
If the store changes or credentials are compromised, these boundaries do
not provide a production authorization scheme. This is not external exactly-once,
remote OAuth, durable graph recovery, or multi-agent orchestration.

**Evaluation.** The frozen local suite contains twenty workflows over the
actual in-memory SDK transport. It scores terminal state, actual permitted
reads, synthetic effects and independent budgets. No-op tool, unapproved
effect, extra step and authorization bypass are detected by negative controls.
The SDK integration tests separately cover protocol/version/transport errors
and read cancellation; the database suite adds concurrent and replay checks.
The evaluator prints `deterministic` and `observed_ms`. Compare only the `deterministic` object with the [saved outcome report](EVALUATION.json): 20 cases passed with zero hard failures. Timing describes the current run and is recorded separately.

**ADR.** Keep the explicit Python loop for a small, inspectable local workflow.
Google ADK documents [template loop/workflows](https://adk.dev/agents/workflow-agents/)
and separate [human input and tool confirmation](https://adk.dev/graphs/human-input/).
ADK may simplify richer orchestration, but we would still need to own durable
effect recording, trusted caller identity and transaction semantics. This
comparison is based on documentation only; no ADK package runs here.
SQLite semantics follow the [transaction documentation](https://www.sqlite.org/lang_transaction.html).

**Defense task.** Extend the read-only surface by one narrowly scoped operation.
Show where identity enters, demonstrate a denial with no payload read, and
explain what a lost response changes about the next allowed action.
