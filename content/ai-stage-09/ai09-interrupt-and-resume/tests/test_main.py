from copy import deepcopy

import pytest

from main import apply_review


@pytest.fixture
def pending():
    return {
        "thread_id": "lab-81", "version": 7, "reviewer": "amira",
        "expires_at": 275, "status": "pending", "proposal": "Move lab to room 18",
    }


@pytest.fixture
def yes():
    return {"thread_id": "lab-81", "version": 7, "approved": True}


@pytest.mark.parametrize(("value", "expected"), [(True, "approved"), (False, "rejected")])
def test_authorized_decision(pending, yes, value, expected):
    yes["approved"] = value
    original = deepcopy(pending)
    result = apply_review(pending, "amira", yes, now=274)
    assert result == {**original, "status": expected}
    assert pending == original and result is not pending


@pytest.mark.parametrize(
    ("reviewer", "field", "value"),
    [
        ("mateo", "version", 7), ("amira", "thread_id", "lab-82"),
        ("amira", "version", 6), ("amira", "version", 7.0),
        ("amira", "approved", "false"), ("amira", "approved", 1),
    ],
)
def test_untrusted_or_stale_leaves_state_unchanged(pending, yes, reviewer, field, value):
    yes[field] = value
    original = deepcopy(pending)
    assert apply_review(pending, reviewer, yes, now=270) == original
    assert pending == original


def test_actor_from_payload_does_not_replace_trusted_identity(pending, yes):
    yes["reviewer"] = "amira"
    result = apply_review(pending, "mateo", yes, now=270)
    assert result["status"] == "pending"


def test_authorized_request_at_deadline_expires(pending, yes):
    assert apply_review(pending, "amira", yes, now=275)["status"] == "expired"


def test_duplicate_or_contradictory_decision_cannot_reopen_terminal_state(pending, yes):
    finalized = apply_review(pending, "amira", yes, now=270)
    for decision in (yes, {**yes, "approved": False}):
        assert apply_review(finalized, "amira", decision, now=271) == finalized
