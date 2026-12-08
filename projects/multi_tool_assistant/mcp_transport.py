"""MCP 2026-07-28 read-only bridge for the local P7 fixtures."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Annotated, Literal

from mcp import Client, StdioServerParameters
from mcp.server import MCPServer
from mcp.shared.exceptions import MCPError
from mcp.types import ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from projects.booking_assistant.contracts import Principal
from projects.multi_tool_assistant.workflow import Observation, Step, SyntheticReads


REVISION = "2026-07-28"
TOOL_ARGS = {"search_notes": "query", "get_booking_summary": "booking_id"}
ROOT = Path(__file__).resolve().parents[2]
DEMO = {
    "north-alice": Principal("north", "alice", frozenset({"notes:read", "booking:read"})),
    "north-bob": Principal("north", "bob", frozenset({"notes:read", "booking:read"})),
    "limited": Principal("north", "alice", frozenset({"notes:read"})),
}


class NoteArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    query: str = Field(min_length=1, max_length=120, pattern=r"\S")


class BookingArgs(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    booking_id: int = Field(gt=0, le=2147483647)


class ReadResult(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    outcome: Literal["ok", "unavailable"]
    value: str = Field(default="", max_length=2048)


def create_read_server(actor: Principal, service=None, observe=None):
    # Actor is set by the operator/host before the connection, not via _meta.
    service = service if service is not None else SyntheticReads()
    args_by_name = {"search_notes": NoteArgs, "get_booking_summary": BookingArgs}

    async def boundary(ctx, call_next):
        if observe is not None:
            observe(ctx)
        if ctx.method == "tools/call":
            params = ctx.params
            try:
                name = params.get("name") if isinstance(params, dict) else None
                if name not in args_by_name:
                    raise ValueError("unknown tool")
                args_by_name[name].model_validate(params.get("arguments"))
            except (ValueError, TypeError):
                raise MCPError(code=-32602, message="invalid tool request") from None
        return await call_next(ctx)

    server = MCPServer("pythoria-read-lab", version="1", middleware=[boundary],
                       log_level="WARNING", subscriptions=False)
    readonly = ToolAnnotations(read_only_hint=True, destructive_hint=False,
                               idempotent_hint=True, open_world_hint=False)

    async def dispatch(step):
        try:
            result = await service.read(actor, step)
            return ReadResult(outcome=result.outcome, value=result.value if result.outcome == "ok" else "")
        except Exception:
            return ReadResult(outcome="unavailable")

    @server.tool(annotations=readonly)
    async def search_notes(query: Annotated[str, Field(strict=True, min_length=1, max_length=120)]) -> ReadResult:
        """Search permitted local fixture notes."""
        return await dispatch(Step("search_notes", query))

    @server.tool(annotations=readonly)
    async def get_booking_summary(booking_id: Annotated[int, Field(strict=True, gt=0, le=2147483647)]) -> ReadResult:
        """Read a permitted local synthetic booking summary."""
        return await dispatch(Step("get_booking_summary", booking_id))

    return server


def stdio_params(actor_alias: str):
    if actor_alias not in DEMO:
        raise ValueError("unknown local fixture")
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "projects.multi_tool_assistant.mcp_transport", actor_alias],
        cwd=ROOT,
    )


class MCPReads:
    """Caller-bound P7 service over one already-entered SDK Client."""
    def __init__(self, client: Client, actor: Principal):
        self.client = client
        self.actor = actor

    async def read(self, actor, step):
        if (actor != self.actor or self.client.protocol_version != REVISION
                or step.action not in TOOL_ARGS):
            return Observation(step.action, "unavailable")
        try:
            result = await self.client.call_tool(step.action, {TOOL_ARGS[step.action]: step.argument})
            if result.is_error:
                return Observation(step.action, "unavailable")
            parsed = ReadResult.model_validate(result.structured_content)
            return Observation(step.action, parsed.outcome, parsed.value if parsed.outcome == "ok" else "")
        except (MCPError, ValidationError, RuntimeError, TimeoutError):
            return Observation(step.action, "unavailable")


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in DEMO:
        raise SystemExit("Choose a local synthetic actor alias.")
    create_read_server(DEMO[sys.argv[1]]).run("stdio")


if __name__ == "__main__":
    main()
