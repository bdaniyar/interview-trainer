from contextlib import closing
import json
import sqlite3
import subprocess
import sys

import pytest
from langgraph.checkpoint.sqlite import SqliteSaver

from projects.durable_langgraph_workflow.approval_demo import build_graph


def invoke(db, command, *args):
    result = subprocess.run(
        [sys.executable, "-m", "projects.durable_langgraph_workflow.approval_restart",
         command, str(db), *args],
        check=True, capture_output=True, text=True, timeout=20,
    )
    return json.loads(result.stdout)


@pytest.mark.parametrize(("action", "status", "last"), [
    ("approve", "approved", "record"),
    ("reject", "rejected", "decline"),
])
def test_decision_after_process_exit(tmp_path, action, status, last):
    db = tmp_path / "approval.sqlite"

    first = invoke(db, "start")
    assert first["status"] == "paused" and first["trace"] == ["prepare", "review.enter"]
    scope = ["--thread", first["thread"]]
    wrong = invoke(db, "approve", *scope, "--operator", "dana", "--version", "2", "--tick", "120")
    stale = invoke(db, "approve", *scope, "--operator", "mina", "--version", "1")
    wrong_thread = invoke(db, "approve", "--thread", "other", "--operator", "mina", "--version", "2")
    assert all(x["status"] == "not_applied" and x["trace"] == [] for x in (wrong, stale, wrong_thread))
    right = [*scope, "--operator", "mina", "--version", "2"]
    final = invoke(db, action, *right)
    assert final["pid"] != first["pid"]
    assert final["status"] == status and final["trace"] == ["review.enter", last]
    repeated = invoke(db, action, *right)
    assert repeated["status"] == "already_decided" and repeated["trace"] == []
    assert repeated["result"] == final["result"]


def test_expiry_remains_terminal_after_restart_even_with_earlier_tick(tmp_path):
    db = tmp_path / "late.sqlite"
    first = invoke(db, "start")
    scope = ["--thread", first["thread"], "--operator", "mina", "--version", "2"]
    late = invoke(db, "approve", *scope, "--tick", "120")
    assert late["status"] == "expired"

    for retry in ("approve", "reject"):
        reopened = invoke(db, retry, *scope, "--tick", "100")
        assert reopened["pid"] != late["pid"]
        assert reopened["status"] == "expired" and reopened["trace"] == []

    assert late["trace"] == ["review.enter"]
    with closing(sqlite3.connect(db)) as connection:
        graph = build_graph([], checkpointer=SqliteSaver(connection))
        state = graph.get_state({"configurable": {"thread_id": first["thread"]}})
        assert state.next == () and state.values["expired"] is True
        assert "approved" not in state.values and "result" not in state.values
