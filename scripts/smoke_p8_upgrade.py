"""Continue real SQLite checkpoints written by the R5 implementations before the review fixes."""

import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
P8 = "projects.durable_langgraph_workflow"
APPROVAL_REV = "2396966c3c7ab0aac7164ee4793d4c405d13b021"
DELIVERY_REV = "a04dbed2a20591fd80e590303a529b68fdcc1315"


def previous_code(revision, target):
    archive = subprocess.check_output([
        "git", "archive", revision, "projects/durable_langgraph_workflow", "projects/booking_assistant",
    ], cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(archive)) as source:
        source.extractall(target, filter="data")
    return target


def cli(checkout, module, *args, expected_exit=0):
    result = subprocess.run(
        [sys.executable, "-m", module, *map(str, args)], cwd=checkout,
        env={"LANGSMITH_TRACING": "false", "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True, text=True, timeout=30,
    )
    if result.returncode != expected_exit:
        raise RuntimeError(f"{module} {args[0]} exited {result.returncode}: {result.stderr}")
    if expected_exit == 0:
        return json.loads(result.stdout)


def verify_upgrade(work):
    before_approval_fix = previous_code(APPROVAL_REV, work / "old-approval")
    actor = ("--actor", "north-alice")
    read_db = work / "retrieval.sqlite"
    paused = cli(before_approval_fix, P8, "start", read_db, "--new", *actor, "--topic", "schedule")
    resumed = cli(ROOT, P8, "resume", read_db, *actor, "--thread-id", paused["thread_id"])
    assert paused["status"] == "paused" and resumed["status"] == "answered"
    assert resumed["read_calls"] == 0 and resumed["events"] == ["retrieved", "answered"]

    approval = P8 + ".approval_restart"
    approval_db = work / "approval.sqlite"
    paused = cli(before_approval_fix, approval, "start", approval_db)
    decision = ("approve", approval_db, "--thread", paused["thread"], "--operator", "mina",
                "--version", paused["version"])
    assert cli(ROOT, approval, *decision, "--tick", 120)["status"] == "expired"
    replay = cli(ROOT, approval, *decision, "--tick", 100)
    assert replay["status"] == "expired" and replay["trace"] == []

    before_delivery_fix = previous_code(DELIVERY_REV, work / "old-delivery")
    delivery = P8 + ".delivery_demo"
    delivery_db = work / "delivery.sqlite"
    pending = cli(before_delivery_fix, delivery, "start", delivery_db, "--new", *actor)
    scope = (*actor, "--thread-id", pending["thread_id"])
    review = cli(ROOT, delivery, "inspect", delivery_db, *scope)
    assert review["proposal"]["draft"] == "Семинар начинается в 10:00."
    assert review["effects"] == []
    accepted = cli(ROOT, delivery, "approve", delivery_db, *scope, "--revision", review["proposal"]["revision"])
    assert accepted["checkpoint"]["status"] == "delivered"
    assert accepted["effects"] == [accepted["checkpoint"]["receipt"]]

    pending = cli(before_delivery_fix, delivery, "start", delivery_db, *actor)
    scope = (*actor, "--thread-id", pending["thread_id"])
    # This legacy CLI accepted revision 1 for its fixed proposal.
    cli(before_delivery_fix, delivery, "approve", delivery_db, *scope, "--revision", 1,
        "--crash", "after_effect", expected_exit=74)
    crashed = cli(before_delivery_fix, delivery, "inspect", delivery_db, *scope)
    assert crashed["checkpoint"]["status"] == "approved" and len(crashed["effects"]) == 1
    for _ in range(2):
        recovered = cli(ROOT, delivery, "resume", delivery_db, *scope)
        assert recovered["checkpoint"]["status"] == "delivered"
        assert recovered["effects"] == crashed["effects"] == [recovered["checkpoint"]["receipt"]]


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        verify_upgrade(Path(directory))
    print("P8 upgrade passed: retrieval, durable expiry, review, and crash replay with the original receipt.")
