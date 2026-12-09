"""Compare a direct and LangChain read-only booking route behind one UI contract."""
from __future__ import annotations

import asyncio
import json
from math import isfinite
from dataclasses import dataclass, field

from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langsmith import tracing_context

from projects.booking_assistant.bookings import BookingRepository, Tools
from projects.booking_assistant.contracts import Principal
from tools.langchain_verify.booking_tools import for_booking_request
from tools.langchain_verify.scripted import ScriptedChatModel


@dataclass(frozen=True)
class Limits:
    steps: int = 2
    calls: int = 1
    output_bytes: int = 512
    timeout: float = 2.0

    def __post_init__(self):
        if (any(type(n) is not int or not 0 <= n <= cap for n, cap in (
                (self.steps, 8), (self.calls, 8), (self.output_bytes, 8192)))
                or type(self.timeout) not in (int, float) or not isfinite(self.timeout)
                or not 0 < self.timeout <= 30):
            raise ValueError("invalid local resource limits")


@dataclass
class Trace:
    limits: Limits
    steps: int = 0
    calls: int = 0
    output_bytes: int = 0
    events: list[tuple[str, str]] = field(default_factory=list)

    def before_model(self):
        if self.steps >= self.limits.steps:
            raise Stop("step_budget")
        self.steps += 1
        self.events.append(("model", "start"))

    def before_tool(self):
        if self.calls >= self.limits.calls:
            raise Stop("call_budget")
        self.calls += 1
        self.events.append(("tool", "start"))

    def observation(self, body):
        size = len(body.encode("utf-8"))
        if self.output_bytes + size > self.limits.output_bytes:
            self.events.append(("tool", "output_budget"))
            raise Stop("output_budget")
        self.output_bytes += size
        outcome = read_outcome(body).get("outcome")
        self.events.append(("tool", outcome if outcome in {
            "ok", "unavailable", "invalid_arguments"
        } else "unavailable"))


class Stop(RuntimeError):
    pass


class Bounds(AgentMiddleware):
    """Application-owned positive limits; no retry is hidden inside a hook."""
    def __init__(self, trace: Trace):
        self.trace = trace

    async def awrap_model_call(self, request, handler):
        self.trace.before_model()
        return await handler(request)

    async def awrap_tool_call(self, request, handler):
        self.trace.before_tool()
        if request.tool is None or request.tool_call.get("name") not in {
            "get_booking", "list_my_bookings"
        }:
            self.trace.events.append(("tool", "unavailable"))
            raise Stop("unavailable")
        response = await handler(request)
        if not isinstance(response, ToolMessage) or not isinstance(response.content, str):
            raise Stop("unavailable")
        self.trace.observation(response.content)
        return response


def read_outcome(body):
    if body in {"invalid_arguments", "unavailable"}:
        return {"outcome": body}
    data = json.loads(body)
    if not isinstance(data, dict):
        raise Stop("unavailable")
    return data


@dataclass(frozen=True)
class Result:
    status: str
    bookings: tuple[tuple[int, str], ...] = ()


@dataclass(frozen=True)
class Evidence:
    result: Result
    trace: Trace


class BookingMock(ScriptedChatModel):
    """Deterministic fixture using native tool calls and a real model interface."""
    operation: str
    arguments: dict
    repeat: bool = False

    def bind_tools(self, tools, *, tool_choice=None, **kwargs):
        return self

    def _generate(self, messages, stop=None, **kwargs):
        self._requests += 1
        if self.fail:
            raise RuntimeError("internal fixture failure")
        observed = [m for m in messages if isinstance(m, ToolMessage)]
        if observed and not self.repeat:
            response = AIMessage(content="request finished")
        else:
            response = AIMessage(content="", tool_calls=[{
                "name": self.operation, "args": self.arguments, "id": f"t{len(observed)}"
            }])
        return ChatResult(generations=[ChatGeneration(message=response)])


def format_result(data):
    outcome = data.get("outcome")
    if outcome not in {"ok", "unavailable", "invalid_arguments"}:
        return Result("unavailable")
    if outcome != "ok":
        return Result(outcome)
    return Result("ok", tuple((row["booking_id"], row["status"]) for row in data["bookings"]))


async def read_booking(mode: str, actor: Principal, operation: str, arguments: dict, *,
                       repository: BookingRepository | None = None, limits: Limits = Limits(),
                       delay: float = 0.0, fail: bool = False, repeat: bool = False) -> Evidence:
    """Internal fixture inputs only. Exposes neither a network service nor writes."""
    if mode not in {"direct", "langchain"}:
        raise ValueError("unknown path")
    trace = Trace(limits)
    tools = Tools(repository if repository is not None else BookingRepository())

    async def direct():
        trace.before_model()
        if delay:
            await asyncio.sleep(delay)
        if fail:
            raise RuntimeError("fixture failed")
        while True:
            trace.before_tool()
            if operation not in {"get_booking", "list_my_bookings"}:
                raise Stop("unavailable")
            reply = await tools.execute(actor, "lc-read", operation, json.dumps(arguments))
            encoded = json.dumps(reply.model_dump(mode="json", exclude_none=True), ensure_ascii=False)
            trace.observation(encoded)
            trace.before_model()
            if delay:
                await asyncio.sleep(delay)
            if not repeat:
                return format_result(read_outcome(encoded))

    async def framework():
        model = BookingMock(message=AIMessage(content="unused"), operation=operation,
                            arguments=arguments, fail=fail, pause=delay, repeat=repeat)
        graph = create_agent(model, for_booking_request(tools, actor), middleware=[Bounds(trace)])
        with tracing_context(enabled=False):
            state = await graph.ainvoke({"messages": [HumanMessage(content="Fixture read request")]},
                                        config={"recursion_limit": 2 * (limits.steps + limits.calls) + 8})
        observations = [m for m in state["messages"] if isinstance(m, ToolMessage)]
        if len(observations) != 1:
            raise Stop("unavailable")
        return format_result(read_outcome(observations[0].content))

    try:
        async with asyncio.timeout(limits.timeout):
            result = await (direct() if mode == "direct" else framework())
    except Stop as stop:
        result = Result(str(stop))
    except TimeoutError:
        result = Result("deadline")
    except Exception:
        result = Result("unavailable")
    trace.events.append(("terminal", result.status))
    return Evidence(result, trace)
