# P7: Multi-tool Assistant, in progress

14D contains the offline, read-only core. A fixed router or a finite scripted
planner supplies actions. A single executor checks the trusted request, scope
and exact arguments, calls synthetic read services, and produces a terminal
result. The planner can neither call a write function nor grant permissions.
A proposal remains inert in 14E; no approval store or booking cancellation.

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
