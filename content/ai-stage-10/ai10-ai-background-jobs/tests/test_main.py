import pytest

from main import ingest_progress


def batch(attempt, index):
    return {"type": "batch", "attempt": attempt, "index": index}


def action(kind, attempt):
    return {"type": kind, "attempt": attempt}


CANCEL = {"type": "cancel"}


@pytest.mark.parametrize(
    ("events", "status", "attempt", "batches"),
    [
        ([], "staging", 1, []),
        ([batch(1, 0), action("activate", 1)], "staging", 1, [0]),
        ([batch(1, 1), batch(1, 0)], "staging", 1, [0, 1]),
        ([batch(1, 1), batch(1, 1), action("activate", 1)], "staging", 1, [1]),
        ([batch(1, -1), batch(1, 2), action("activate", 1)], "staging", 1, []),
        ([batch(2, 0)], "staging", 1, []),
        ([batch(1, 0), action("retry", 1), batch(1, 1), action("activate", 2)], "staging", 2, [0]),
        ([batch(1, 0), action("retry", 1), batch(2, 1), action("activate", 1)], "staging", 2, [0, 1]),
        ([batch(1, 0), action("retry", 1), batch(2, 1), action("activate", 2)], "active", 2, [0, 1]),
        ([action("retry", 1), action("retry", 1)], "staging", 2, []),
        ([batch(1, 0), action("retry", 1), action("retry", 2), batch(2, 1), action("activate", 2)], "failed", 2, [0]),
        ([batch(1, 1), CANCEL, batch(1, 0), action("activate", 1)], "cancelled", 1, [1]),
        ([batch(1, 0), batch(1, 1), action("activate", 1), CANCEL, action("retry", 1)], "active", 1, [0, 1]),
        ([CANCEL, action("retry", 1)], "cancelled", 1, []),
    ],
    ids=[
        "initial", "partial-activation", "complete-needs-activation", "duplicate-batch", "invalid-index",
        "unknown-attempt", "stale-batch", "stale-activation", "restart-activation",
        "redelivered-retry", "retry-exhausted", "cancel-before-activation", "cancel-after-activation", "early-cancel",
    ],
)
def test_ingestion_lifecycle(events, status, attempt, batches):
    before = [item.copy() for item in events]
    assert ingest_progress("i4", "i5", 2, 2, events) == {
        "status": status, "active_version": "i5" if status == "active" else "i4",
        "attempt": attempt, "staged_batches": batches,
    }
    assert events == before


def test_first_attempt_can_consume_entire_retry_budget():
    assert ingest_progress("old", "new", 1, 1, [action("retry", 1)]) == {
        "status": "failed", "active_version": "old", "attempt": 1, "staged_batches": [],
    }


def test_unused_old_batches_cannot_activate_a_larger_version():
    events = [batch(1, 0), batch(1, 1), action("activate", 1)]
    assert ingest_progress("old", "new", 3, 4, events) == {
        "status": "staging", "active_version": "old", "attempt": 1, "staged_batches": [0, 1],
    }
