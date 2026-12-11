import json
import subprocess
import sys

import pytest


@pytest.mark.parametrize(("action", "status", "last"), [
    ("approve", "approved", "record"),
    ("reject", "rejected", "decline"),
])
def test_decision_after_process_exit(tmp_path, action, status, last):
    db = tmp_path / "approval.sqlite"

    def invoke(command, *args):
        result = subprocess.run(
            [sys.executable, "-m", "projects.durable_langgraph_workflow.approval_restart",
             command, str(db), *args],
            check=True, capture_output=True, text=True, timeout=20,
        )
        return json.loads(result.stdout)

    first = invoke("start")
    assert first["status"] == "paused" and first["trace"] == ["prepare", "review.enter"]
    scope = ["--thread", first["thread"]]
    wrong = invoke("approve", *scope, "--operator", "dana", "--version", "2")
    stale = invoke("approve", *scope, "--operator", "mina", "--version", "1")
    wrong_thread = invoke("approve", "--thread", "other", "--operator", "mina", "--version", "2")
    assert all(x["status"] == "not_applied" and x["trace"] == [] for x in (wrong, stale, wrong_thread))
    right = [*scope, "--operator", "mina", "--version", "2"]
    final = invoke(action, *right)
    assert final["pid"] != first["pid"]
    assert final["status"] == status and final["trace"] == ["review.enter", last]
    repeated = invoke(action, *right)
    assert repeated["status"] == "already_decided" and repeated["trace"] == []
    assert repeated["result"] == final["result"]

def test_expired_decision_does_not_enter_node(tmp_path):
    db = tmp_path / "late.sqlite"
    command = [sys.executable, "-m", "projects.durable_langgraph_workflow.approval_restart"]
    subprocess.run([*command, "start", str(db)], check=True, capture_output=True, timeout=20)
    result = subprocess.run(
        [*command, "approve", str(db), "--thread", "seminar-approval",
         "--operator", "mina", "--version", "2", "--tick", "120"],
        check=True, capture_output=True, text=True, timeout=20,
    )
    status = json.loads(result.stdout)
    assert status["status"] == "expired" and status["trace"] == []
