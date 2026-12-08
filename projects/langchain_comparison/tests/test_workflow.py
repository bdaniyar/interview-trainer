import asyncio
import socket

import pytest

from projects.booking_assistant.bookings import BookingRepository
from projects.booking_assistant.contracts import Principal
from projects.langchain_comparison.workflow import Limits, Result, read_booking


ACTOR = Principal("north", "alice", frozenset({"booking:read"}))


@pytest.fixture(autouse=True)
def no_provider_network(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("The local fixture cannot open an external connection")
    monkeypatch.setattr(socket.socket, "connect", deny)


@pytest.mark.parametrize("operation,args,limits,extras,expected,reads", [
    ("get_booking", {"booking_id": 42}, Limits(), {}, Result("ok", ((42,"confirmed"),)), 1),
    ("list_my_bookings", {}, Limits(), {}, Result("ok", ((42,"confirmed"), (43,"pending"))), 2),
    ("get_booking", {"booking_id": 44}, Limits(), {}, Result("unavailable"), 0),
    ("get_booking", {"booking_id": "42"}, Limits(), {}, Result("invalid_arguments"), 0),
    ("get_booking", {"booking_id": 42, "subject":"bob"}, Limits(), {}, Result("invalid_arguments"), 0),
    ("propose_cancel", {"booking_id": 42}, Limits(), {}, Result("unavailable"), 0),
    ("get_booking", {"booking_id": 42}, Limits(calls=0), {}, Result("call_budget"), 0),
    ("get_booking", {"booking_id": 42}, Limits(steps=1), {}, Result("step_budget"), 1),
    ("get_booking", {"booking_id": 42}, Limits(output_bytes=1), {}, Result("output_budget"), 1),
    ("get_booking", {"booking_id": 42}, Limits(timeout=.025), {"delay":.3}, Result("deadline"), 0),
    ("get_booking", {"booking_id": 42}, Limits(), {"fail":True}, Result("unavailable"), 0),
    ("get_booking", {"booking_id": 42}, Limits(), {"repeat":True}, Result("call_budget"), 1),
])
def test_shared_contract_and_effects(operation, args, limits, extras, expected, reads):
    async def run():
        for path in ("direct", "langchain"):
            repo = BookingRepository()
            out = await read_booking(path, ACTOR, operation, args,
                                     repository=repo, limits=limits, **extras)
            assert out.result == expected, path
            assert len(repo.reads) == reads and not repo.writes
            assert out.trace.events[-1] == ("terminal", expected.status)
            assert "42" not in str(out.trace.events)
            assert "internal fixture failure" not in str(out.trace.events)
            if extras.get("fail"):
                assert out.trace.steps == 1 and out.trace.calls == 0
    asyncio.run(run())


def test_cancelled_at_caller_is_not_handled_as_failure_or_retried():
    async def run():
        for mode in ("direct","langchain"):
            repo = BookingRepository()
            task = asyncio.create_task(read_booking(mode, ACTOR, "get_booking", {"booking_id":42},
                                                   repository=repo, delay=2.0))
            await asyncio.sleep(.01)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            assert not repo.reads and not repo.writes
    asyncio.run(run())


def test_double_retry_negative_control_through_real_model_boundary(monkeypatch):
    from projects.langchain_comparison import workflow

    seen = []
    original = workflow.BookingMock._generate

    def spy(self, *a, **kw):
        seen.append("attempt")
        return original(self, *a, **kw)

    monkeypatch.setattr(workflow.BookingMock, "_generate", spy)

    async def scenario():
        return await read_booking("langchain", ACTOR, "get_booking", {"booking_id":42}, fail=True)

    async def assert_single_attempt():
        seen.clear()
        assert (await scenario()).result.status == "unavailable"
        assert seen == ["attempt"], "one provider attempt"

    asyncio.run(assert_single_attempt())

    async def bad(self, request, handler):
        self.trace.before_model()
        try:
            return await handler(request)
        except RuntimeError:
            return await handler(request)  # deliberate duplicate attempt, test only

    monkeypatch.setattr(workflow.Bounds, "awrap_model_call", bad)
    with pytest.raises(AssertionError, match="one provider attempt"):
        asyncio.run(assert_single_attempt())
