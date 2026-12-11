"""A local read workflow with an application-owned thread registry."""

from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass
from operator import add
from pathlib import Path
import re
import sqlite3
from typing import Annotated, Literal, NotRequired, TypedDict
from uuid import uuid4

from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context

from projects.booking_assistant.contracts import Principal


STATE_VERSION = 1
TOPICS = ("schedule", "parking")
_LAB_APPLICATION_ID = 0x50383031
_THREAD_ID = re.compile(r"[0-9a-f]{32}")
_NOTES = {
    ("north", "alice", "schedule"): "Семинар начинается в 10:00.",
    ("north", "bob", "schedule"): "Семинар начинается в 11:00.",
    ("south", "alice", "schedule"): "Семинар начинается в 14:00.",
}

ReadNote = Callable[[Principal, str], str | None]
Terminal = Literal["answered", "insufficient_evidence"]
Event = Literal["retrieved", "answered", "abstained"]


class WorkflowState(TypedDict):
    state_version: int
    topic: str
    status: Terminal | Literal["started", "paused"]
    events: Annotated[list[Event], add]
    evidence: NotRequired[str | None]


@dataclass(frozen=True)
class Result:
    thread_id: str
    status: Literal["paused", "answered", "insufficient_evidence"]
    next: tuple[str, ...]
    answer: str | None
    events: tuple[Event, ...]
    state_version: int = STATE_VERSION


class LabUnavailable(Exception):
    """The file is absent, already exists at creation, or is not a P8 lab."""


class ThreadUnavailable(Exception):
    """The caller cannot use this thread, including when the ID is unknown."""


class CheckpointUnavailable(Exception):
    """An owned thread lacks a supported post-retrieval checkpoint."""


def read_fixture(actor: Principal, topic: str) -> str | None:
    return _NOTES.get((*actor.owner, topic))


@contextmanager
def open_lab(
    path: Path, *, create: bool = False, read_note: ReadNote = read_fixture
) -> Iterator["Workflow"]:
    """Open a dedicated SQLite file. Creation exclusively claims a new path."""
    path = Path(path).absolute()
    created = False
    initialized = False
    try:
        if create:
            path.touch(mode=0o600, exist_ok=False)
            created = True
        with closing(sqlite3.connect(
            path.as_uri() + "?mode=rw", uri=True, timeout=3, check_same_thread=False
        )) as connection:
            if create:
                connection.executescript(f"""
                    BEGIN;
                    PRAGMA application_id = {_LAB_APPLICATION_ID};
                    CREATE TABLE p8_threads (
                        thread_id TEXT PRIMARY KEY NOT NULL,
                        tenant TEXT NOT NULL,
                        subject TEXT NOT NULL
                    );
                    COMMIT;
                """)
                initialized = True
            marker, = connection.execute("PRAGMA application_id").fetchone()
            if marker != _LAB_APPLICATION_ID:
                raise LabUnavailable()
            yield Workflow(connection, read_note)
    except (OSError, sqlite3.Error) as exc:
        if created and not initialized:
            path.unlink(missing_ok=True)
        raise LabUnavailable() from exc


class Workflow:
    def __init__(self, connection: sqlite3.Connection, read_note: ReadNote):
        self.connection = connection
        self.read_note = read_note

    def _compile(self, actor: Principal):
        def retrieve(state: WorkflowState):
            return {
                "evidence": self.read_note(actor, state["topic"]),
                "status": "paused",
                "events": ["retrieved"],
            }

        def route(state: WorkflowState) -> Literal["answer", "abstain"]:
            return "abstain" if state["evidence"] is None else "answer"

        def answer(_state: WorkflowState):
            return {"status": "answered", "events": ["answered"]}

        def abstain(_state: WorkflowState):
            return {"status": "insufficient_evidence", "events": ["abstained"]}

        builder = StateGraph(WorkflowState)
        builder.add_node("retrieve", retrieve)
        builder.add_node("answer", answer)
        builder.add_node("abstain", abstain)
        builder.add_edge(START, "retrieve")
        builder.add_conditional_edges("retrieve", route)
        builder.add_edge("answer", END)
        builder.add_edge("abstain", END)
        # The graph state and checkpoint metadata use primitive values.
        serializer = JsonPlusSerializer(allowed_json_modules=(), allowed_msgpack_modules=())
        saver = SqliteSaver(self.connection, serde=serializer)
        return builder.compile(checkpointer=saver, interrupt_after=["retrieve"])

    def start(self, actor: Principal, topic: str) -> Result:
        if "notes:read" not in actor.scopes:
            raise ThreadUnavailable()
        if type(topic) is not str or topic not in TOPICS:
            raise ValueError("unsupported fixture topic")
        thread_id = uuid4().hex
        with self.connection:
            self.connection.execute(
                "INSERT INTO p8_threads (thread_id, tenant, subject) VALUES (?, ?, ?)",
                (thread_id, *actor.owner),
            )

        config = {"configurable": {"thread_id": thread_id}}
        with tracing_context(enabled=False):
            graph = self._compile(actor)
            initial: WorkflowState = {
                "topic": topic,
                "state_version": STATE_VERSION,
                "status": "started",
                "events": [],
            }
            graph.invoke(initial, config, durability="sync")
            result = self._inspect(graph, config, thread_id)
        if result.status != "paused":
            raise CheckpointUnavailable()
        return result

    def resume(self, actor: Principal, thread_id: str) -> Result:
        if (
            "notes:read" not in actor.scopes
            or type(thread_id) is not str
            or _THREAD_ID.fullmatch(thread_id) is None
        ):
            raise ThreadUnavailable()
        if self.connection.execute(
            "SELECT 1 FROM p8_threads WHERE thread_id = ? AND tenant = ? AND subject = ?",
            (thread_id, *actor.owner),
        ).fetchone() is None:
            raise ThreadUnavailable()

        config = {"configurable": {"thread_id": thread_id}}
        with tracing_context(enabled=False):
            graph = self._compile(actor)
            checkpoint = self._inspect(graph, config, thread_id)
            if checkpoint.status != "paused":
                return checkpoint
            graph.invoke(None, config, durability="sync")
            result = self._inspect(graph, config, thread_id)
        if result.status == "paused":
            raise CheckpointUnavailable()
        return result

    @staticmethod
    def _inspect(graph, config, thread_id: str) -> Result:
        try:
            snapshot = graph.get_state(config)
        except (KeyError, TypeError, ValueError, NotImplementedError, sqlite3.DatabaseError) as exc:
            raise CheckpointUnavailable() from exc

        values = snapshot.values
        if (
            not isinstance(values, dict)
            or type(values.get("state_version")) is not int
            or values["state_version"] != STATE_VERSION
            or values.get("topic") not in TOPICS
            or "evidence" not in values
        ):
            raise CheckpointUnavailable()
        evidence = values["evidence"]
        if evidence is not None and (type(evidence) is not str or not evidence.strip()):
            raise CheckpointUnavailable()

        node = "abstain" if evidence is None else "answer"
        terminal = "insufficient_evidence" if evidence is None else "answered"
        terminal_event = "abstained" if evidence is None else "answered"
        events = values.get("events")
        if snapshot.next == (node,) and values.get("status") == "paused" and events == ["retrieved"]:
            return Result(thread_id, "paused", snapshot.next, None, ("retrieved",))
        if not snapshot.next and values.get("status") == terminal and events == ["retrieved", terminal_event]:
            return Result(thread_id, terminal, (), evidence, ("retrieved", terminal_event))
        raise CheckpointUnavailable()
