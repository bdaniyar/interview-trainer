from copy import deepcopy

import pytest

from main import decide_action


def _context(**changes):
    return {
        "actor": ("dawn", "jo"),
        "owner": ("dawn", "jo"),
        "policy_version": 9,
        "operations": {"read", "write"},
        "targets": {"cart-note", "lobby-sign"},
        "approval": None,
    } | changes


def _proposal(**changes):
    return {
        "origin": "session",
        "operation": "read",
        "target": "cart-note",
        "policy_version": 9,
        "proposal_id": "note-1",
    } | changes


def _approval(**changes):
    return {
        "actor": ("dawn", "jo"),
        "operation": "write",
        "target": "cart-note",
        "policy_version": 9,
        "proposal_id": "note-1",
        "consumed": False,
    } | changes


def test_read_without_approval_and_valid_bound_write():
    assert decide_action(_context(), _proposal()) == {"decision": "allow", "reason": "checked"}
    context, proposal = _context(approval=_approval()), _proposal(operation="write")
    original = deepcopy((context, proposal))
    assert decide_action(context, proposal) == {"decision": "allow", "reason": "checked"}
    assert (context, proposal) == original


@pytest.mark.parametrize(
    ("context", "proposal", "reason"),
    (
        (_context(), _proposal(origin="document"), "untrusted_origin"),
        (_context(), _proposal(origin="tool"), "untrusted_origin"),
        (_context(), _proposal(origin="provider"), "untrusted_origin"),
        (_context(actor=("dawn", "paz")), _proposal(), "owner_mismatch"),
        (_context(actor=("dusk", "jo")), _proposal(), "owner_mismatch"),
        (_context(operations={"read"}), _proposal(operation="write"), "operation_denied"),
        (_context(), _proposal(target="staff-only"), "target_denied"),
        (_context(), _proposal(policy_version=8), "stale_policy"),
        (_context(), _proposal(operation="write"), "approval_required"),
        (
            _context(approval=_approval(target="lobby-sign")),
            _proposal(operation="write"),
            "approval_required",
        ),
        (
            _context(approval=_approval(consumed=True)),
            _proposal(operation="write"),
            "approval_required",
        ),
        (_context(), _proposal(policy_version=True), "invalid_proposal"),
    ),
)
def test_defensive_regressions(context, proposal, reason):
    assert decide_action(context, proposal) == {"decision": "deny", "reason": reason}


@pytest.mark.parametrize(
    "change",
    (
        {"actor": ("dawn", "paz")},
        {"policy_version": 8},
        {"proposal_id": "note-2"},
        {"operation": "read"},
    ),
)
def test_approval_is_bound_to_every_identifier(change):
    result = decide_action(_context(approval=_approval(**change)), _proposal(operation="write"))
    assert result == {"decision": "deny", "reason": "approval_required"}
