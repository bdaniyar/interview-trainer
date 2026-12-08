"""Bounded, synthetic support workflow; reads only, pending proposals are inert."""
from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from math import isfinite
from typing import Awaitable, Callable, Literal, Protocol

from projects.booking_assistant.bookings import BookingRepository, Tools as BookingTools
from projects.booking_assistant.contracts import Principal


@dataclass(frozen=True)
class Budget:
    steps: int = 4
    calls: int = 3
    output_bytes: int = 2048
    deadline: float = 2.0

    def __post_init__(self):
        if (any(type(n) is not int or not 0 <= n <= m
                for n, m in ((self.steps, 4), (self.calls, 8), (self.output_bytes, 8192)))
                or type(self.deadline) not in (int, float) or not isfinite(self.deadline)
                or not 0 < self.deadline <= 30):
            raise ValueError("invalid budgets")


@dataclass(frozen=True)
class Request:
    task: Literal["note", "booking", "review", "review_cancellation"]
    query: str = ""
    booking_id: int | None = None


@dataclass(frozen=True)
class Step:
    action: Literal["search_notes", "get_booking_summary", "propose", "finish"]
    argument: str | int | None = None


@dataclass(frozen=True)
class Observation:
    action: str
    outcome: Literal["ok", "unavailable"]
    value: str = ""


@dataclass(frozen=True)
class Pending:
    booking_id: int


@dataclass(frozen=True)
class Result:
    status: Literal["completed", "failed", "exhausted", "pending_approval"]
    reason: str
    observations: tuple[Observation, ...]
    trace: tuple[tuple[str, str], ...]
    steps: int
    calls: int
    output_bytes: int
    proposal: Pending | None = None


class ReadService(Protocol):
    async def read(self, actor: Principal, step: Step) -> Observation: ...


Planner = Callable[[Request, tuple[Observation, ...]], Awaitable[Step]]
REQUIRED = {
    "note": frozenset({"search_notes"}),
    "booking": frozenset({"get_booking_summary"}),
    "review": frozenset({"search_notes", "get_booking_summary"}),
    "review_cancellation": frozenset({"search_notes", "get_booking_summary"}),
}


def valid(request: Request) -> bool:
    return (request.task in REQUIRED
            and ("search_notes" not in REQUIRED[request.task]
                 or type(request.query) is str and 0 < len(request.query.strip()) <= 120)
            and ("get_booking_summary" not in REQUIRED[request.task]
                 or type(request.booking_id) is int and 0 < request.booking_id <= 2147483647))


async def route(request: Request, observations: tuple[Observation, ...]) -> Step:
    """Deterministic application router uses a fixed operation order."""
    completed = {item.action for item in observations}
    if "search_notes" in REQUIRED[request.task] - completed:
        return Step("search_notes", request.query)
    if "get_booking_summary" in REQUIRED[request.task] - completed:
        return Step("get_booking_summary", request.booking_id)
    return Step("propose", request.booking_id) if request.task == "review_cancellation" else Step("finish")


def scripted(*steps: Step) -> Planner:
    """A repeatable local planner, no model service or ambient tools."""
    choices = iter(steps)

    async def plan(request, observations):
        return next(choices, Step("finish"))

    return plan


async def execute(request: Request, actor: Principal, service: ReadService, *,
                  planner: Planner = route, budget: Budget = Budget()) -> Result:
    observed = []
    trace = []
    steps = calls = output_bytes = 0

    def stop(status, reason, proposal=None):
        trace.append(("terminal", reason))
        # A failed workflow exposes no partial observations to API consumers.
        public = tuple(observed) if status in {"completed", "pending_approval"} else ()
        return Result(status, reason, public, tuple(trace), steps, calls, output_bytes, proposal)

    if not valid(request):
        return stop("failed", "invalid_request")
    try:
        async with asyncio.timeout(budget.deadline):
            while steps < budget.steps:
                steps += 1
                trace.append(("plan", "start"))
                choice = await planner(request, tuple(observed))
                completed = {item.action for item in observed}
                if not isinstance(choice, Step):
                    return stop("failed", "invalid_transition")
                if choice.action == "finish":
                    if choice.argument is not None or completed != REQUIRED[request.task] or request.task == "review_cancellation":
                        return stop("failed", "invalid_transition")
                    return stop("completed", "completed")
                if choice.action == "propose":
                    if (request.task != "review_cancellation" or completed != REQUIRED[request.task]
                            or type(choice.argument) is not int or choice.argument != request.booking_id):
                        return stop("failed", "invalid_transition")
                    # No externally effectful action is exposed inside this loop.
                    return stop("pending_approval", "pending_approval", Pending(request.booking_id))
                if choice.action not in REQUIRED[request.task]:
                    return stop("failed", "invalid_transition")
                if choice.action in completed:
                    return stop("exhausted", "no_progress")
                expected = request.query if choice.action == "search_notes" else request.booking_id
                if type(choice.argument) is not type(expected) or choice.argument != expected:
                    return stop("failed", "invalid_transition")
                if calls >= budget.calls:
                    return stop("exhausted", "call_budget")
                calls += 1
                trace.append(("tool", "start"))
                item = await service.read(actor, choice)
                if (not isinstance(item, Observation) or item.action != choice.action
                        or item.outcome not in {"ok", "unavailable"} or not isinstance(item.value, str)):
                    return stop("failed", "invalid_observation")
                trace.append(("tool", item.outcome))
                if item.outcome != "ok":
                    return stop("failed", "unavailable")
                size = len(item.value.encode("utf-8"))
                if output_bytes + size > budget.output_bytes:
                    return stop("exhausted", "output_budget")
                output_bytes += size
                observed.append(item)
            return stop("exhausted", "step_budget")
    except TimeoutError:
        return stop("exhausted", "deadline")
    except Exception:
        return stop("failed", "service_error")


class SyntheticReads:
    """Only owned note text and P3 summaries; these are disposable fixtures."""
    def __init__(self, repository: BookingRepository | None = None):
        self.bookings = BookingTools(repository if repository is not None else BookingRepository())
        self.notes = {
            ("north", "alice"): ("Policies: booking reviews take one working day.",),
            ("north", "bob"): ("Policies: keep a copy of your receipt.",),
            ("south", "alice"): ("Policies: the south desk closes at five.",),
        }

    async def read(self, actor, step):
        if step.action == "search_notes":
            if "notes:read" not in actor.scopes:
                return Observation(step.action, "unavailable")
            data = [s for s in self.notes.get(actor.owner, ())
                    if step.argument.casefold() in s.casefold()]
            if not data:
                return Observation(step.action, "unavailable")
            return Observation(step.action, "ok", "\n".join(data))
        if step.action == "get_booking_summary":
            outcome = await self.bookings.execute(
                actor, "p7-read", "get_booking", json.dumps({"booking_id": step.argument}),
            )
            if outcome.outcome != "ok":
                return Observation(step.action, "unavailable")
            return Observation(step.action, "ok", json.dumps([
                row.model_dump(mode="json") for row in outcome.bookings
            ]))
        return Observation(step.action, "unavailable")
