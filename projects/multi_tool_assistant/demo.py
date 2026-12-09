"""Interactive local-only approval demonstration over the genuine stdio server."""
import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory

from mcp import Client

from projects.booking_assistant.contracts import Principal
from projects.multi_tool_assistant.approvals import ApprovalStore, UnknownOutcome
from projects.multi_tool_assistant.mcp_transport import DEMO, MCPReads, stdio_params
from projects.multi_tool_assistant.workflow import Request, execute


async def propose():
    caller = DEMO["north-alice"]
    async with Client(stdio_params("north-alice")) as client:
        result = await execute(Request("review_cancellation","Policies",42),caller,MCPReads(client,caller))
    if result.status != "pending_approval" or result.proposal is None:
        raise SystemExit(f"Read workflow ended: {result.reason}")
    return result.proposal


def main():
    pending = asyncio.run(propose())
    operator = Principal("north", "alice", frozenset({"booking:cancel"}))
    with TemporaryDirectory(prefix="pythoria-p7-demo-") as folder:
        path = Path(folder) / "demo.sqlite3"
        store = ApprovalStore(path, create=True)
        store.seed(operator,pending.booking_id)
        proposal = store.synthesize_pending(operator,pending)
        print(f"Synthetic cancellation proposal for lab booking {pending.booking_id}; no effect yet.")
        try:
            agreed = input("Type approve to simulate explicit operator approval: ").strip() == "approve"
        except EOFError:
            agreed = False
        store.operator_decision(operator,proposal,pending.booking_id,allow=agreed)
        if not agreed:
            print("Denied; synthetic effects:",store.count_effects())
            return
        try:
            store.execute(operator,proposal,pending.booking_id,simulate_lost_reply=True)
        except UnknownOutcome:
            reopened = ApprovalStore(path)
            effect = reopened.reconcile(operator,proposal,pending.booking_id)
            assert effect is not None
            print("Reconciled after simulated lost response; synthetic effects:",reopened.count_effects())


if __name__ == "__main__":
    main()
