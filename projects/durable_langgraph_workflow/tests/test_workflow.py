import json
from pathlib import Path
import sqlite3
import subprocess
import sys

from langgraph.checkpoint.sqlite import SqliteSaver
from langsmith import tracing_context
import pytest

from projects.booking_assistant.contracts import Principal
from projects.durable_langgraph_workflow.workflow import (
    CheckpointUnavailable,
    LabUnavailable,
    ThreadUnavailable,
    open_lab,
    read_fixture,
)


MODULE = "projects.durable_langgraph_workflow"
ROOT = Path(__file__).resolve().parents[3]
SCOPE = frozenset({"notes:read"})
ALICE = Principal("north", "alice", SCOPE)
BOB = Principal("north", "bob", SCOPE)
SOUTH_ALICE = Principal("south", "alice", SCOPE)
REVOKED = Principal("north", "alice", frozenset())


@pytest.fixture
def cli(tmp_path):
    guard = tmp_path / "sitecustomize.py"
    guard.write_text("""
import socket

def deny(*args, **kwargs):
    raise AssertionError("network access is disabled for this test")

socket.create_connection = deny
socket.getaddrinfo = deny
socket.socket.connect = deny
socket.socket.connect_ex = deny
""")
    env = {
        "PYTHONPATH": f"{tmp_path}:{ROOT}",
        "PYTHONDONTWRITEBYTECODE": "1",
        "LANGSMITH_TRACING": "true",
    }

    def run(*args, code=0):
        result = subprocess.run(
            [sys.executable, "-m", MODULE, *map(str, args)],
            env=env, cwd=ROOT, text=True, capture_output=True, timeout=20,
        )
        assert result.returncode == code, (result.stdout, result.stderr)
        assert not result.stderr
        return json.loads(result.stdout)

    return run


@pytest.mark.parametrize(
    "topic,next_node,status,answer,terminal_event",
    [
        ("schedule", "answer", "answered", "Семинар начинается в 10:00.", "answered"),
        ("parking", "abstain", "insufficient_evidence", None, "abstained"),
    ],
)
def test_restart_uses_persisted_checkpoint_without_retrieving_again(
    tmp_path, cli, topic, next_node, status, answer, terminal_event
):
    db = tmp_path / "checkpoint.sqlite3"
    paused = cli("start", db, "--new", "--actor", "north-alice", "--topic", topic)
    assert paused["status"] == "paused"
    assert paused["next"] == [next_node]
    assert paused["events"] == ["retrieved"]
    assert paused["answer"] is None and paused["read_calls"] == 1
    assert paused["state_version"] == 1 and db.is_file()

    # subprocess.run has collected the first process before resume starts.
    resumed = cli("resume", db, "--actor", "north-alice", "--thread-id", paused["thread_id"])
    assert resumed == paused | {
        "status": status, "next": [], "answer": answer, "read_calls": 0,
        "events": ["retrieved", terminal_event], "pid": resumed["pid"],
    }
    assert resumed["pid"] != paused["pid"]

    repeated = cli("resume", db, "--actor", "north-alice", "--thread-id", paused["thread_id"])
    assert repeated | {"pid": resumed["pid"]} == resumed


def test_authorization_checks_precede_checkpoint_reads(tmp_path, monkeypatch):
    db = tmp_path / "checkpoint.sqlite3"
    with open_lab(db, create=True) as workflow:
        parent = workflow.start(ALICE, "schedule")

    def unexpected_checkpoint_access(*_args, **_kwargs):
        pytest.fail("unauthorized request reached the checkpointer")

    monkeypatch.setattr(SqliteSaver, "get_tuple", unexpected_checkpoint_access)
    with open_lab(db, read_note=unexpected_checkpoint_access) as workflow:
        for actor, identifier in (
            (BOB, parent.thread_id),
            (SOUTH_ALICE, parent.thread_id),
            (REVOKED, parent.thread_id),
            (ALICE, "0" * 32),
            (ALICE, "invalid id"),
        ):
            with pytest.raises(ThreadUnavailable):
                workflow.resume(actor, identifier)


def test_cli_denies_unknown_thread_and_other_owner_identically(tmp_path, cli):
    db = tmp_path / "checkpoint.sqlite3"
    paused = cli("start", db, "--new", "--actor", "north-alice", "--topic", "schedule")
    denied = cli("resume", db, "--actor", "north-bob", "--thread-id", paused["thread_id"], code=2)
    missing = cli("resume", db, "--actor", "north-alice", "--thread-id", "0" * 32, code=2)
    assert denied == missing == {"error": "thread_unavailable"}


def test_multiple_threads_are_isolated_in_one_saver(tmp_path):
    db = tmp_path / "checkpoint.sqlite3"
    reads = []

    def observe_read(actor, topic):
        reads.append((actor.owner, topic))
        return read_fixture(actor, topic)

    with open_lab(db, create=True, read_note=observe_read) as workflow:
        north = workflow.start(ALICE, "schedule")
        missing = workflow.start(ALICE, "parking")
        south = workflow.start(SOUTH_ALICE, "schedule")
    assert len({north.thread_id, missing.thread_id, south.thread_id}) == 3

    with open_lab(db, read_note=observe_read) as workflow:
        assert workflow.resume(SOUTH_ALICE, south.thread_id).answer == "Семинар начинается в 14:00."
        assert workflow.resume(ALICE, north.thread_id).answer == "Семинар начинается в 10:00."
        assert workflow.resume(ALICE, missing.thread_id).status == "insufficient_evidence"
    assert reads == [(ALICE.owner, "schedule"), (ALICE.owner, "parking"), (SOUTH_ALICE.owner, "schedule")]


def test_missing_checkpoint_for_registered_thread_fails_closed(tmp_path):
    db = tmp_path / "checkpoint.sqlite3"
    with open_lab(db, create=True) as workflow:
        paused = workflow.start(ALICE, "schedule")
        SqliteSaver(workflow.connection).delete_thread(paused.thread_id)

    def unexpected_read(*_args):
        pytest.fail("resume attempted a new retrieval for a missing checkpoint")

    with open_lab(db, read_note=unexpected_read) as workflow:
        with pytest.raises(CheckpointUnavailable):
            workflow.resume(ALICE, paused.thread_id)


def test_unreadable_checkpoint_for_registered_thread_fails_closed(tmp_path):
    db = tmp_path / "checkpoint.sqlite3"
    with open_lab(db, create=True) as workflow:
        paused = workflow.start(ALICE, "schedule")
        with workflow.connection:
            updated = workflow.connection.execute(
                """UPDATE checkpoints SET checkpoint = ? WHERE thread_id = ?
                   AND checkpoint_ns = '' AND checkpoint_id = (
                       SELECT max(checkpoint_id) FROM checkpoints
                       WHERE thread_id = ? AND checkpoint_ns = ''
                   )""",
                (b"", paused.thread_id, paused.thread_id),
            )
            assert updated.rowcount == 1

    def unexpected_read(*_args):
        pytest.fail("resume attempted a new retrieval for unreadable state")

    with open_lab(db, read_note=unexpected_read) as workflow:
        with pytest.raises(ThreadUnavailable):
            workflow.resume(BOB, paused.thread_id)
        with pytest.raises(CheckpointUnavailable):
            workflow.resume(ALICE, paused.thread_id)


@pytest.mark.parametrize(
    "invalid_values",
    [{"state_version": 2}, {"evidence": ""}, {"topic": "unknown"}, {"events": ["unrecognized"]}],
)
def test_unsupported_or_invalid_state_fails_closed(tmp_path, invalid_values):
    db = tmp_path / "checkpoint.sqlite3"
    with open_lab(db, create=True) as workflow:
        paused = workflow.start(ALICE, "schedule")
        graph = workflow._compile(ALICE)
        config = {"configurable": {"thread_id": paused.thread_id}}
        with tracing_context(enabled=False):
            graph.update_state(config, invalid_values, as_node="retrieve")

    def unexpected_read(*_args):
        pytest.fail("resume attempted a new retrieval for invalid state")

    with open_lab(db, read_note=unexpected_read) as workflow:
        with pytest.raises(CheckpointUnavailable):
            workflow.resume(ALICE, paused.thread_id)


def test_refuses_to_open_or_overwrite_an_unrelated_database(tmp_path):
    db = tmp_path / "other.sqlite3"
    with sqlite3.connect(db) as other:
        other.execute("CREATE TABLE sample (value TEXT)")
        other.execute("INSERT INTO sample VALUES (?)", ("fixture",))
    other.close()
    before = db.read_bytes()

    for create in (False, True):
        with pytest.raises(LabUnavailable):
            with open_lab(db, create=create):
                pytest.fail("opened a foreign database")
    assert db.read_bytes() == before
    absent = tmp_path / "missing.sqlite3"
    with pytest.raises(LabUnavailable):
        with open_lab(absent):
            pytest.fail("opened an absent database")
    assert not absent.exists()
