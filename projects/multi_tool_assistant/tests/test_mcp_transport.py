import asyncio
import json
import sys
from pathlib import Path

import pytest
from mcp import Client
from mcp.shared.exceptions import MCPError

from projects.multi_tool_assistant.mcp_transport import DEMO, REVISION, MCPReads, create_read_server, stdio_params
from projects.multi_tool_assistant.workflow import Request, Step, SyntheticReads, execute


@pytest.mark.parametrize("transport", ["memory", "stdio"])
def test_real_sdk_discovery_list_tool_and_workflow(transport):
    async def test():
        actor = DEMO["north-alice"]
        captured = []
        server = (create_read_server(actor, observe=lambda ctx: captured.append(ctx.method))
                  if transport == "memory" else stdio_params("north-alice"))
        async with Client(server, read_timeout_seconds=2.0) as client:
            assert client.protocol_version == REVISION
            assert client.session.discover_result is not None
            names = {t.name for t in (await client.list_tools()).tools}
            assert names == {"search_notes", "get_booking_summary"}
            read = await client.call_tool("get_booking_summary", {"booking_id": 42})
            assert not read.is_error and read.structured_content["outcome"] == "ok"
            result = await execute(Request("review", "Policies", 42), actor, MCPReads(client, actor))
            assert result.status == "completed" and result.calls == 2
            assert (await client.call_tool("get_booking_summary", {"booking_id": 44})).structured_content["outcome"] == "unavailable"
        if transport == "memory":
            assert "server/discover" in captured and "initialize" not in captured
    asyncio.run(test())


@pytest.mark.parametrize("name,args", [
    ("get_booking_summary", {"booking_id": "42"}), ("get_booking_summary", {"booking_id": True}),
    ("get_booking_summary", {"booking_id": 42.0}), ("get_booking_summary", {"booking_id": 42, "tenant": "south"}),
    ("search_notes", {"query": ""}), ("search_notes", {"query": "x" * 121}), ("unknown", {}),
])
def test_invalid_rpc_args_before_service_reads(name,args):
    async def test():
        service = SyntheticReads()
        async with Client(create_read_server(DEMO["north-alice"], service)) as client:
            with pytest.raises(MCPError, match="invalid tool request"):
                await client.call_tool(name, args)
            assert not service.bookings.repository.reads and not service.bookings.invocations
    asyncio.run(test())


def test_meta_is_not_authority_and_closed_transport_is_not_success():
    async def test():
        actor = DEMO["limited"]
        service = SyntheticReads()
        async with Client(create_read_server(actor, service)) as client:
            fake = {"principal": {"scopes": ["booking:read"], "subject": "alice"}}
            result = await client.call_tool("get_booking_summary", {"booking_id":42}, meta=fake)
            assert result.structured_content["outcome"] == "unavailable"
            adapter = MCPReads(client, actor)
            assert (await adapter.read(DEMO["north-alice"], Step("get_booking_summary",42))).outcome == "unavailable"
            assert not service.bookings.repository.reads
        result = await execute(Request("booking", booking_id=42), actor, adapter)
        assert result.status == "failed" and not result.observations
    asyncio.run(test())


def test_raw_sdk_stdio_wire_and_version_validation(tmp_path):
    async def test():
        root = Path(__file__).resolve().parents[3]
        process = await asyncio.create_subprocess_exec(sys.executable, "-m",
            "projects.multi_tool_assistant.mcp_transport", "north-alice", cwd=root,
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        async def exchange(id_, method, version=REVISION, **params):
            entry = {"jsonrpc":"2.0","id":id_,"method":method,"params":{
                "_meta":{"io.modelcontextprotocol/protocolVersion":version, "io.modelcontextprotocol/clientCapabilities":{}}, **params}}
            process.stdin.write(json.dumps(entry).encode()+b"\n")
            await process.stdin.drain()
            wire = await asyncio.wait_for(process.stdout.readline(), 2)
            payload = json.loads(wire)
            assert payload["id"] == id_ and payload["jsonrpc"] == "2.0"
            return payload
        try:
            discovery = await exchange(1,"server/discover")
            assert REVISION in discovery["result"]["supportedVersions"]
            assert "tools" in discovery["result"]["capabilities"]
            assert (await exchange(2,"tools/list", "1900-01-01"))["error"]["code"] == -32022
            assert (await exchange(3,"tools/call",name="get_booking_summary", arguments={"booking_id":True}))["error"]["code"] == -32602
            assert (await exchange(4,"unregistered/test"))["error"]["code"] == -32601
            listed = await exchange(5,"tools/list")
            assert {tool["name"] for tool in listed["result"]["tools"]} == {"search_notes","get_booking_summary"}
            call = await exchange(6,"tools/call",name="get_booking_summary",arguments={"booking_id":42})
            assert call["result"]["structuredContent"]["outcome"] == "ok"
            summary = {
                "protocolVersion": REVISION, "methods": ["server/discover", "tools/list", "tools/call"],
                "resultFields": {name:sorted(result["result"]) for name,result in (
                    ("discovery",discovery),("list",listed),("call",call))},
                "errors": [-32022,-32602,-32601],
            }
            (tmp_path / "summary.json").write_text(json.dumps(summary))
            print(json.dumps(summary))
        finally:
            process.stdin.close()
            await asyncio.wait_for(process.wait(), 3)
        assert process.returncode == 0
    asyncio.run(test())


def test_legacy_negotiation_is_documentedly_separate():
    async def check():
        seen = []
        async with Client(create_read_server(DEMO["north-alice"], observe=lambda ctx: seen.append(ctx.method)),
                          mode="legacy") as client:
            assert client.protocol_version != REVISION
            assert "initialize" in seen and "server/discover" not in seen
            assert not (await client.call_tool("search_notes", {"query":"Policies"})).is_error
            adapter = MCPReads(client, DEMO["north-alice"])
            assert (await adapter.read(DEMO["north-alice"], Step("search_notes","Policies"))).outcome == "unavailable"
    asyncio.run(check())


def test_cancelled_memory_tool_cleans_up():
    async def check():
        actor = DEMO["north-alice"]
        entered, closed = asyncio.Event(), asyncio.Event()

        class Slow:
            async def read(self, actor, step):
                entered.set()
                try:
                    await asyncio.sleep(10)
                finally:
                    closed.set()

        async with Client(create_read_server(actor, Slow()), read_timeout_seconds=2.0) as client:
            task = asyncio.create_task(MCPReads(client, actor).read(actor, Step("search_notes","Policies")))
            await asyncio.wait_for(entered.wait(), 1)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            await asyncio.wait_for(closed.wait(), 1)
    asyncio.run(check())
