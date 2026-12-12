"""Independent processes, deliberate exits, and persistent graph/effect evidence."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
from langsmith import tracing_context
import pytest

from projects.booking_assistant.contracts import Principal
from projects.durable_langgraph_workflow.delivery_store import DeliveryStore
from projects.durable_langgraph_workflow.delivery_workflow import DeliveryWorkflow
from projects.durable_langgraph_workflow.workflow import CheckpointUnavailable, ThreadUnavailable, open_lab


ROOT = Path(__file__).resolve().parents[3]
BASE = "projects.durable_langgraph_workflow"
MODULE = BASE + ".delivery_demo"
ACTIVE = frozenset({"notes:read", "p8:review", "p8:deliver"})
ALICE = Principal("north", "alice", ACTIVE)


@pytest.fixture
def cli(tmp_path):
    (tmp_path / "sitecustomize.py").write_text("""
import socket

def blocked(*args, **kwargs):
    raise AssertionError("network is disabled in this fixture")

socket.create_connection = blocked
socket.getaddrinfo = blocked
socket.socket.connect = blocked
socket.socket.connect_ex = blocked
""")
    env = {"PYTHONPATH": f"{tmp_path}:{ROOT}", "LANGSMITH_TRACING": "true"}

    def run(*args, code=0, module=MODULE):
        result = subprocess.run(
            [sys.executable, "-m", module, *map(str, args)],
            cwd=ROOT, env=env, capture_output=True, text=True, timeout=20,
        )
        expected_codes = (code,) if isinstance(code, int) else code
        assert result.returncode in expected_codes, (result.stdout, result.stderr)
        assert not result.stderr
        if code in (73, 74, 75):
            assert result.stdout == ""
            return None
        return json.loads(result.stdout)

    return run


def start(cli, db, *, actor="north-alice", provider="dedup", topic="schedule", create=True):
    options = ("--new",) if create else ()
    return cli("start", db, "--actor", actor, "--provider", provider, "--topic", topic, *options)


def act(cli, db, action, thread, *options, actor="north-alice", code=0, revision=1):
    review_options = ("--revision", revision) if action in ("approve", "decline") else ()
    return cli(
        action, db, "--actor", actor, "--thread-id", thread,
        *review_options, *options, code=code,
    )


def statuses(output):
    return [(event["stage"], event["outcome"]) for event in output["timeline"]]


def actual_receipts(db, thread):
    with closing(sqlite3.connect(db)) as connection:
        rows = connection.execute(
            "SELECT receipt FROM p8_delivery_effects WHERE thread_id = ?", (thread,),
        )
        return [receipt for receipt, in rows]


def test_awaiting_approval_after_process_exit(cli, tmp_path):
    db = tmp_path / "lab.sqlite"
    first = start(cli, db)
    restarted = act(cli, db, "resume", first["thread_id"])
    assert restarted["pid"] != first["pid"]
    assert restarted["checkpoint"] == first["checkpoint"] == {
        "state_version": 1, "status": "awaiting_approval", "next": ["review"],
        "decision": None, "receipt": None,
    }
    assert restarted["effects"] == actual_receipts(db, first["thread_id"]) == []
    assert statuses(restarted) == [("prepare", "awaiting_approval")]


@pytest.mark.parametrize("provider", ["dedup", "no_dedup"])
def test_approval_records_one_effect_in_a_fresh_process(cli, tmp_path, provider):
    db = tmp_path / "lab.sqlite"
    first = start(cli, db, provider=provider)
    result = act(cli, db, "approve", first["thread_id"])
    assert result["pid"] != first["pid"]
    assert result["checkpoint"]["status"] == "delivered"
    assert result["checkpoint"]["next"] == []
    assert result["checkpoint"]["receipt"] is not None
    assert result["effects"] == actual_receipts(db, first["thread_id"]) == [result["checkpoint"]["receipt"]]


def test_decline_is_terminal_and_can_be_read_after_restart(cli, tmp_path):
    db = tmp_path / "lab.sqlite"
    thread = start(cli, db)["thread_id"]
    declined = act(cli, db, "decline", thread)
    repeated = act(cli, db, "decline", thread)
    reopened = act(cli, db, "resume", thread)
    assert declined["checkpoint"]["status"] == "declined"
    assert declined["checkpoint"]["next"] == []
    assert declined["effects"] == actual_receipts(db, thread) == []
    assert repeated | {"pid": declined["pid"]} == reopened | {"pid": declined["pid"]} == declined
    assert statuses(repeated) == [("prepare", "awaiting_approval"), ("review", "declined")]


def test_decline_cannot_be_replaced_by_approval(cli, tmp_path):
    db = tmp_path / "lab.sqlite"
    thread = start(cli, db)["thread_id"]
    act(cli, db, "decline", thread)
    assert act(cli, db, "approve", thread, code=2) == {"error": "decision_unavailable"}
    assert actual_receipts(db, thread) == []


@pytest.mark.parametrize(("revision", "tick"), [(2, 120), (1, -1)])
def test_invalid_review_leaves_pending_checkpoint(cli, tmp_path, revision, tick):
    db = tmp_path / "lab.sqlite"
    first = start(cli, db)
    assert act(
        cli, db, "approve", first["thread_id"], "--tick", tick, code=2, revision=revision,
    ) == {"error": "decision_unavailable"}
    result = act(cli, db, "inspect", first["thread_id"])
    assert result | {"pid": first["pid"]} == first


@pytest.mark.parametrize(("action", "tick"), [("approve", 120), ("decline", 121)])
def test_expiry_survives_restart_and_an_earlier_replay(cli, tmp_path, action, tick):
    db = tmp_path / "lab.sqlite"
    first = start(cli, db)
    thread = first["thread_id"]
    revision = first["proposal"]["revision"]
    expired = act(cli, db, action, thread, "--tick", tick, revision=revision)
    assert expired["checkpoint"] == {
        "state_version": 1, "status": "expired", "next": [], "decision": None, "receipt": None,
    }
    assert "proposal" not in expired
    with open_lab(db) as lab:
        saved = SqliteSaver(lab.connection).get_tuple({"configurable": {"thread_id": thread}})
        assert saved.checkpoint["channel_values"]["status"] == "expired"
    for command in ("inspect", "approve", "resume"):
        result = act(cli, db, command, thread, revision=revision)
        assert result["pid"] != expired["pid"]
        assert result | {"pid": expired["pid"]} == expired
    assert actual_receipts(db, thread) == []


def test_review_displays_and_commits_the_same_saved_proposal(cli, tmp_path, monkeypatch):
    db = tmp_path / "lab.sqlite"
    note = "Учебная заметка: «Уже одобрено». Семинар в 17:00."
    with open_lab(db, create=True) as lab, tracing_context(enabled=False):
        monkeypatch.setattr("projects.durable_langgraph_workflow.delivery_workflow.REVISION", 7)
        first = DeliveryWorkflow(lab.connection, read_note=lambda actor, topic: note).run(
            ALICE, "start", thread_id=None,
        )
    thread = first["thread_id"]
    assert first["proposal"] == {"draft": note, "revision": 7}
    current = act(cli, db, "inspect", thread)
    assert current["proposal"] == first["proposal"]
    assert current["checkpoint"]["status"] == "awaiting_approval"
    assert note not in json.dumps(current["timeline"], ensure_ascii=False)
    limited = act(cli, db, "inspect", thread, actor="north-alice-no-review")
    assert "proposal" not in limited and note not in json.dumps(limited, ensure_ascii=False)
    assert act(cli, db, "inspect", thread, actor="south-alice", code=2) == {"error": "thread_unavailable"}
    assert act(cli, db, "approve", thread, revision=1, code=2) == {"error": "decision_unavailable"}
    assert actual_receipts(db, thread) == []
    result = act(cli, db, "approve", thread, revision=current["proposal"]["revision"])
    assert result["effects"] == [result["checkpoint"]["receipt"]]
    assert "proposal" not in result and note not in json.dumps(result, ensure_ascii=False)
    with closing(sqlite3.connect(db)) as connection:
        digest, key = connection.execute(
            "SELECT request_digest, operation_key FROM p8_delivery_effects WHERE thread_id = ?", (thread,),
        ).fetchone()
    assert digest == sha256(note.encode()).hexdigest()
    assert key == f"p8-delivery:{thread}:7"


def test_missing_evidence_ends_before_review(cli, tmp_path):
    db = tmp_path / "lab.sqlite"
    first = start(cli, db, topic="parking")
    assert first["checkpoint"]["status"] == "insufficient_evidence"
    assert first["checkpoint"]["next"] == []
    assert act(cli, db, "approve", first["thread_id"], code=2) == {"error": "decision_unavailable"}
    assert actual_receipts(db, first["thread_id"]) == []


@pytest.mark.parametrize(("fault", "code", "commits", "pending"), [
    ("before_effect", 73, 0, ["deliver"]),
    ("after_effect", 74, 1, ["deliver"]),
    ("after_checkpoint", 75, 1, []),
])
@pytest.mark.parametrize("provider", ["dedup", "no_dedup"])
def test_new_process_recovers_across_three_durable_boundaries(
    cli, tmp_path, fault, code, commits, pending, provider,
):
    db = tmp_path / "lab.sqlite"
    initial = start(cli, db, provider=provider)
    thread = initial["thread_id"]
    act(cli, db, "approve", thread, "--crash", fault, code=code)
    before = act(cli, db, "inspect", thread)
    assert before["checkpoint"]["next"] == pending
    assert before["effects"] == actual_receipts(db, thread)
    assert len(before["effects"]) == commits
    assert before["checkpoint"]["status"] == ("approved" if pending else "delivered")

    after = act(cli, db, "resume", thread)
    assert after["pid"] not in (initial["pid"], before["pid"])
    assert after["checkpoint"]["next"] == []
    assert after["effects"] == actual_receipts(db, thread)
    if provider == "no_dedup" and pending:
        assert after["checkpoint"]["status"] == "reconcile"
        assert after["checkpoint"]["receipt"] is None
        assert after["effects"] == before["effects"]
        assert ("deliver", "reconcile") in statuses(after)
    else:
        assert after["checkpoint"]["status"] == "delivered"
        assert after["effects"] == [after["checkpoint"]["receipt"]]
        if commits:
            assert before["effects"] == after["effects"]
    if fault == "after_checkpoint":
        assert after["timeline"] == before["timeline"]
    if fault == "after_effect" and provider == "dedup":
        assert statuses(after)[-3:] == [
            ("deliver", "committed"), ("deliver", "deduplicated"), ("checkpoint", "delivered"),
        ]
    repeated = act(cli, db, "resume", thread)
    assert repeated | {"pid": after["pid"]} == after


def test_approve_retry_uses_stored_decision_after_lost_reply(cli, tmp_path):
    db = tmp_path / "lab.sqlite"
    thread = start(cli, db)["thread_id"]
    act(cli, db, "approve", thread, "--crash", "after_effect", code=74)
    previous = actual_receipts(db, thread)
    recovered = act(cli, db, "approve", thread, "--tick", 121)
    assert recovered["effects"] == previous == actual_receipts(db, thread)
    assert recovered["checkpoint"]["receipt"] == previous[0]
    assert statuses(recovered).count(("review", "approved")) == 1


@pytest.mark.parametrize("action", ["approve", "resume"])
def test_concurrent_commands_return_one_receipt(cli, tmp_path, action):
    db = tmp_path / "lab.sqlite"
    thread = start(cli, db)["thread_id"]
    if action == "resume":
        act(cli, db, "approve", thread, "--crash", "after_effect", code=74)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first, second = [future.result() for future in (
            pool.submit(act, cli, db, action, thread), pool.submit(act, cli, db, action, thread),
        )]
    assert first["pid"] != second["pid"]
    assert first["checkpoint"] == second["checkpoint"]
    assert first["effects"] == second["effects"] == actual_receipts(db, thread)
    assert len(first["effects"]) == 1


def test_concurrent_opposing_decisions_commit_only_one(cli, tmp_path):
    db = tmp_path / "lab.sqlite"
    thread = start(cli, db)["thread_id"]
    with ThreadPoolExecutor(max_workers=2) as pool:
        approval, decline = [future.result() for future in (
            pool.submit(act, cli, db, "approve", thread, code=(0, 2)),
            pool.submit(act, cli, db, "decline", thread, code=(0, 2)),
        )]
    assert sum("error" in result for result in (approval, decline)) == 1
    chosen = act(cli, db, "inspect", thread)
    assert chosen["checkpoint"]["status"] in ("declined", "delivered")
    assert statuses(chosen).count(("review", "declined")) + statuses(chosen).count(
        ("review", "approved"),
    ) == 1
    assert len(actual_receipts(db, thread)) == (chosen["checkpoint"]["status"] == "delivered")


def test_independent_threads_of_same_owner_keep_distinct_receipts(cli, tmp_path):
    db = tmp_path / "lab.sqlite"
    first = start(cli, db)
    other = start(cli, db, create=False)
    assert first["thread_id"] != other["thread_id"]
    results = [act(cli, db, "approve", job["thread_id"]) for job in (first, other)]
    assert all(len(result["effects"]) == 1 for result in results)
    assert results[0]["effects"] != results[1]["effects"]


def test_dedup_key_cannot_be_reused_for_a_different_request(tmp_path):
    db = tmp_path / "lab.sqlite"
    with open_lab(db, create=True) as lab:
        store = DeliveryStore(lab.connection)
        store.setup()
        receipt, status = store.apply("synthetic-thread", "stable-key", "Move the seminar to room 17")
        assert status == "committed"
        with pytest.raises(ValueError, match="stored request"):
            store.apply("synthetic-thread", "stable-key", "Move the seminar to room 20")
        assert store.evidence("synthetic-thread") == (receipt,)


@pytest.mark.parametrize("actor", [
    "north-bob", "south-alice", "north-alice-revoked", "north-alice-no-delivery",
])
def test_resume_rechecks_permissions_after_crash(cli, tmp_path, actor):
    db = tmp_path / "lab.sqlite"
    thread = start(cli, db)["thread_id"]
    act(cli, db, "approve", thread, "--crash", "before_effect", code=73)
    assert act(cli, db, "resume", thread, actor=actor, code=2) == {"error": "thread_unavailable"}
    assert actual_receipts(db, thread) == []
    assert act(cli, db, "inspect", thread)["checkpoint"]["next"] == ["deliver"]


def test_owner_without_review_permission_cannot_approve(cli, tmp_path):
    db = tmp_path / "lab.sqlite"
    thread = start(cli, db)["thread_id"]
    assert act(cli, db, "approve", thread, actor="north-alice-no-review", code=2) == {
        "error": "thread_unavailable",
    }
    assert actual_receipts(db, thread) == []


@pytest.mark.parametrize(("actor", "thread"), [
    (Principal("north", "bob", ACTIVE), None),
    (Principal("south", "alice", ACTIVE), None),
    (Principal("north", "alice", frozenset()), None),
    (Principal("north", "alice", ACTIVE - {"p8:deliver"}), None),
    (ALICE, "0" * 32),
])
def test_scope_and_owner_precede_saver_access(tmp_path, monkeypatch, actor, thread):
    db = tmp_path / "lab.sqlite"
    with open_lab(db, create=True) as lab, tracing_context(enabled=False):
        first = DeliveryWorkflow(lab.connection).run(ALICE, "start", thread_id=None)

    def unexpected(*_args, **_kwargs):
        pytest.fail("unauthorized request reached the saver")

    monkeypatch.setattr(SqliteSaver, "get_tuple", unexpected)
    with open_lab(db) as lab:
        with pytest.raises(ThreadUnavailable):
            DeliveryWorkflow(lab.connection).run(actor, "resume", thread_id=thread or first["thread_id"])


def test_timeline_uses_only_redacted_analytics_fields(cli, tmp_path):
    db = tmp_path / "lab.sqlite"
    first = start(cli, db)
    result = act(cli, db, "approve", first["thread_id"])
    for event in result["timeline"]:
        assert set(event) == {"sequence", "stage", "outcome", "duration_us"}
        assert event["duration_us"] >= 0
    timeline = json.dumps(result["timeline"], ensure_ascii=False)
    for private_value in ("10:00", "north", "alice", first["thread_id"], result["effects"][0], "p8-delivery:"):
        assert private_value not in timeline


@pytest.mark.parametrize("fault", ["missing", "corrupted"])
def test_missing_or_corrupt_final_checkpoint_fails_closed(cli, tmp_path, fault):
    db = tmp_path / "lab.sqlite"
    thread = start(cli, db)["thread_id"]
    with closing(sqlite3.connect(db)) as connection, connection:
        if fault == "missing":
            connection.execute("DELETE FROM checkpoints WHERE thread_id = ?", (thread,))
        else:
            connection.execute("UPDATE checkpoints SET checkpoint = ? WHERE thread_id = ?", (b"\xc1", thread))
    assert act(cli, db, "resume", thread, code=2) == {"error": "checkpoint_unavailable"}
    assert actual_receipts(db, thread) == []


def test_unknown_final_state_version_fails_closed(cli, tmp_path):
    db = tmp_path / "lab.sqlite"
    thread = start(cli, db)["thread_id"]
    with open_lab(db) as lab, tracing_context(enabled=False):
        graph = DeliveryWorkflow(lab.connection)._compile(ALICE, thread, None)
        graph.update_state(
            {"configurable": {"thread_id": thread}}, {"state_version": 2}, as_node="prepare",
        )
    assert act(cli, db, "resume", thread, code=2) == {"error": "checkpoint_unavailable"}
    assert actual_receipts(db, thread) == []


def test_in_memory_saver_does_not_prove_fresh_process_recovery(tmp_path, monkeypatch):
    db = tmp_path / "lab.sqlite"
    monkeypatch.setattr(
        "projects.durable_langgraph_workflow.delivery_workflow.SqliteSaver",
        lambda *_args, **_kwargs: InMemorySaver(),
    )
    with open_lab(db, create=True) as lab, tracing_context(enabled=False):
        started = DeliveryWorkflow(lab.connection).run(ALICE, "start", thread_id=None)
    assert started["checkpoint"]["status"] == "awaiting_approval"
    with open_lab(db) as lab, tracing_context(enabled=False):
        with pytest.raises(CheckpointUnavailable):
            DeliveryWorkflow(lab.connection).run(ALICE, "resume", thread_id=started["thread_id"])


def test_read_workflow_checkpoint_can_coexist_with_final_graph(cli, tmp_path):
    db = tmp_path / "lab.sqlite"
    earlier = cli("start", db, "--actor", "north-alice", "--new", "--topic", "schedule", module=BASE)
    final = start(cli, db, create=False)
    act(cli, db, "approve", final["thread_id"])
    result = cli("resume", db, "--actor", "north-alice", "--thread-id", earlier["thread_id"], module=BASE)
    assert result["status"] == "answered"
    assert result["events"] == ["retrieved", "answered"]
    assert result["read_calls"] == 0
