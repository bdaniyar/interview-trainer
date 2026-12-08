# P7: Multi-tool Assistant, in progress

14D contains the offline, read-only core. A fixed router or a finite scripted
planner supplies actions. A single executor checks the trusted request, scope
and exact arguments, calls synthetic read services, and produces a terminal
result. The planner can neither call a write function nor grant permissions.
A proposal is inert; no approval store, booking cancellation or MCP transport
is shipped in 14D.

```sh
# Pytest and Pydantic via the existing root dev requirements, in a separate venv.
python -m pytest -o addopts='' -q projects/multi_tool_assistant/tests
```

The state is request-local. Steps, tool calls, output bytes and overall deadline
are enforced independently. A repeated observation stops before another read.
A miss, invalid transition, or exhausted budget emits a reason and no partial
observations. Cancellation propagates to the caller and closes in-flight work.
The trace records safe boundary labels and outcomes, not note content, IDs or secrets.
The fixed fixture permissions and stored notes are not real accounts or data.
