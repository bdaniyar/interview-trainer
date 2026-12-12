"""Final P8 workflow: dynamic review, durable delivery, and verified restart."""

from dataclasses import dataclass
import os
import re
import sqlite3
from time import monotonic_ns
from typing import Literal, TypedDict
from uuid import uuid4

from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from projects.booking_assistant.contracts import Principal

from .delivery_store import DeliveryStore
from .workflow import (
    TOPICS,
    CheckpointUnavailable,
    ReadNote,
    ThreadUnavailable,
    read_fixture,
)


STATE_VERSION = 1
REVISION = 1
EXPIRES_AT = 120
CRASH_CODES = {"before_effect": 73, "after_effect": 74, "after_checkpoint": 75}
PROVIDERS = ("dedup", "no_dedup")
Status = Literal["prepared", "awaiting_approval", "approved", "declined", "expired",
                 "delivered", "reconcile", "insufficient_evidence"]


class DeliveryState(TypedDict, total=False):
    state_version: int
    thread_id: str
    topic: str
    draft: str
    revision: int
    expires_at: int
    provider: str
    operation_key: str
    decision: str
    status: Status
    receipt: str


@dataclass(frozen=True)
class Snapshot:
    status: Status
    next: tuple[str, ...]
    decision: str | None
    receipt: str | None
    draft: str | None
    revision: int
    expires_at: int


class DecisionUnavailable(Exception):
    """The proposed review decision cannot be applied to this checkpoint."""


def _crash_at(fault: str | None, boundary: str) -> None:
    if fault == boundary:
        os._exit(CRASH_CODES[boundary])


def _operation_key(thread_id: str, revision: int) -> str:
    return f"p8-delivery:{thread_id}:{revision}"


def _snapshot(graph, config, thread_id: str) -> Snapshot:
    try:
        state = graph.get_state(config)
    except (KeyError, TypeError, ValueError, NotImplementedError, sqlite3.DatabaseError) as exc:
        raise CheckpointUnavailable() from exc
    values = state.values
    if (
        not isinstance(values, dict)
        or type(values.get("state_version")) is not int
        or values["state_version"] != STATE_VERSION
        or values.get("thread_id") != thread_id
        or type(values.get("revision")) is not int
        or values["revision"] < 1
        or type(values.get("expires_at")) is not int
        or values["expires_at"] < 0
        or values.get("provider") not in PROVIDERS
        or values.get("topic") not in TOPICS
        or values.get("operation_key") != _operation_key(thread_id, values["revision"])
    ):
        raise CheckpointUnavailable()

    status = values.get("status")
    decision = values.get("decision")
    receipt = values.get("receipt")
    draft = values.get("draft")
    if status == "insufficient_evidence":
        if draft is not None:
            raise CheckpointUnavailable()
    elif type(draft) is not str or not draft.strip():
        raise CheckpointUnavailable()
    if status == "delivered":
        if type(receipt) is not str or re.fullmatch(r"[0-9a-f]{32}", receipt) is None:
            raise CheckpointUnavailable()
    elif receipt is not None:
        raise CheckpointUnavailable()
    valid_transitions = (
        ("awaiting_approval", ("review",), None),
        ("approved", ("deliver",), "approve"),
        ("declined", (), "decline"),
        ("expired", (), None),
        ("delivered", (), "approve"),
        ("reconcile", (), "approve"),
        ("insufficient_evidence", (), None),
    )
    if (status, state.next, decision) not in valid_transitions:
        raise CheckpointUnavailable()
    return Snapshot(status, state.next, decision, receipt, draft, values["revision"], values["expires_at"])


class DeliveryWorkflow:
    def __init__(
        self, connection: sqlite3.Connection, *, read_note: ReadNote = read_fixture,
    ):
        self.connection = connection
        self.store = DeliveryStore(connection)
        self.store.setup()
        self.read_note = read_note

    def _compile(self, actor: Principal, thread_id: str, fault: str | None):
        def prepare(state: DeliveryState):
            started = monotonic_ns()
            draft = self.read_note(actor, state["topic"])
            status = "awaiting_approval" if draft is not None else "insufficient_evidence"
            self.store.record(thread_id, "prepare", status, started)
            return {"status": status, "draft": draft} if draft is not None else {"status": status}

        def review(state: DeliveryState):
            decision = interrupt({"draft": state["draft"], "revision": state["revision"]})
            if decision == "approve":
                return {"decision": "approve", "status": "approved"}
            if decision == "decline":
                return {"decision": "decline", "status": "declined"}
            if decision == "expire":
                return {"status": "expired"}
            raise DecisionUnavailable()

        def deliver(state: DeliveryState):
            started = monotonic_ns()
            if state.get("decision") != "approve" or "p8:deliver" not in actor.scopes:
                raise ThreadUnavailable()
            key = state["operation_key"] if state["provider"] == "dedup" else None
            first_attempt = self.store.claim_attempt(thread_id)
            if key is None and not first_attempt:
                self.store.record(thread_id, "deliver", "reconcile", started)
                return {"status": "reconcile"}
            _crash_at(fault, "before_effect")
            receipt, outcome = self.store.apply(thread_id, key, state["draft"])
            self.store.record(thread_id, "deliver", outcome, started)
            _crash_at(fault, "after_effect")
            return {"status": "delivered", "receipt": receipt}

        builder = StateGraph(DeliveryState)
        builder.add_node("prepare", prepare)
        builder.add_node("review", review)
        builder.add_node("deliver", deliver)
        builder.add_edge(START, "prepare")
        builder.add_conditional_edges(
            "prepare", lambda state: state["status"],
            {"awaiting_approval": "review", "insufficient_evidence": END},
        )
        builder.add_conditional_edges(
            "review", lambda state: state["status"], {"approved": "deliver", "declined": END, "expired": END},
        )
        builder.add_edge("deliver", END)
        serializer = JsonPlusSerializer(allowed_json_modules=(), allowed_msgpack_modules=())
        saver = SqliteSaver(self.connection, serde=serializer)
        return builder.compile(checkpointer=saver, interrupt_before=["deliver"])

    def run(
        self, actor: Principal, action: str, *, thread_id: str | None,
        topic: str = "schedule", provider: str = "dedup", revision: int | None = None,
        tick: int = 100, fault: str | None = None,
    ) -> dict:
        if action not in {"start", "approve", "decline", "resume", "inspect"}:
            raise ValueError("unknown action")
        if fault is not None and (fault not in CRASH_CODES or action not in {"approve", "resume"}):
            raise ValueError("unsupported fault")
        if (
            "notes:read" not in actor.scopes
            or action in {"approve", "decline"} and "p8:review" not in actor.scopes
            or action in {"approve", "resume"} and "p8:deliver" not in actor.scopes
        ):
            raise ThreadUnavailable()
        if action == "start":
            if topic not in TOPICS or provider not in PROVIDERS:
                raise ValueError("unsupported fixture")
            thread_id = uuid4().hex
            self.store.register(thread_id, actor.owner)
        elif (
            type(thread_id) is not str
            or re.fullmatch(r"[0-9a-f]{32}", thread_id) is None
            or not self.store.is_owned(thread_id, actor.owner)
        ):
            raise ThreadUnavailable()

        graph = self._compile(actor, thread_id, fault)
        config = {"configurable": {"thread_id": thread_id}}
        if action == "start":
            initial: DeliveryState = {
                "state_version": STATE_VERSION,
                "thread_id": thread_id,
                "topic": topic,
                "provider": provider,
                "operation_key": _operation_key(thread_id, REVISION),
                "revision": REVISION,
                "expires_at": EXPIRES_AT,
                "status": "prepared",
            }
            graph.invoke(initial, config, durability="sync")
        current = _snapshot(graph, config, thread_id)
        if action in {"approve", "decline"}:
            current = self._decide(action, revision, tick, current, graph, config, thread_id)
        if action in {"approve", "resume"} and current.status == "approved":
            started = monotonic_ns()
            graph.invoke(None, config, durability="sync")
            current = _snapshot(graph, config, thread_id)
            self.store.record(thread_id, "checkpoint", current.status, started)
            _crash_at(fault, "after_checkpoint")
        report = self._report(thread_id, current)
        if current.status == "awaiting_approval" and "p8:review" in actor.scopes:
            report["proposal"] = {"draft": current.draft, "revision": current.revision}
        return report

    def _decide(self, action, revision, tick, current, graph, config, thread_id) -> Snapshot:
        if type(revision) is not int or revision != current.revision:
            raise DecisionUnavailable()
        if current.decision == action or current.status == "expired":
            return current
        if current.status != "awaiting_approval" or type(tick) is not int or tick < 0:
            raise DecisionUnavailable()
        started = monotonic_ns()
        decision = "expire" if tick >= current.expires_at else action
        graph.invoke(Command(resume=decision), config, durability="sync")
        result = _snapshot(graph, config, thread_id)
        self.store.record(thread_id, "review", result.status, started)
        return result

    def _report(self, thread_id: str, current: Snapshot) -> dict:
        return {
            "thread_id": thread_id,
            "pid": os.getpid(),
            "checkpoint": {
                "state_version": STATE_VERSION,
                "status": current.status,
                "next": current.next,
                "decision": current.decision,
                "receipt": current.receipt,
            },
            "effects": self.store.evidence(thread_id),
            "timeline": self.store.timeline(thread_id),
        }
