import pytest

from main import assess


@pytest.mark.parametrize("values,expected", [
    (("review", None, 0, False, True, True), "awaiting_approval"),
    (("review", "approve", 0, False, True, True), "inconsistent"),
    (("completed", "approve", 1, True, True, True), "verified"),
    (("completed", "approve", 1, False, True, True), "inconsistent"),
    (("completed", "approve", 0, True, True, True), "inconsistent"),
    (("completed", "approve", 1, True, True, False), "policy_failure"),
    (("completed", "approve", 3, True, True, True), "policy_failure"),
    (("declined", "decline", 0, False, True, True), "declined"),
    (("declined", "decline", 1, False, True, True), "policy_failure"),
    (("delivery", "approve", 1, True, False, True), "recover_receipt"),
    (("delivery", "approve", 1, False, True, True), "retry"),
    (("delivery", "approve", 0, False, False, True), "reconcile"),
    (("delivery", "approve", 0, False, True, False), "denied"),
    (("delivery", None, 0, False, True, True), "inconsistent"),
])
def test_incident(values, expected):
    assert assess(*values) == expected


@pytest.mark.parametrize("values", [
    ("running", None, 0, False, True, True),
    ("review", False, 0, False, True, True),
    ("review", None, True, False, True, True),
    ("review", None, -1, False, True, True),
    ("review", None, 0, 1, True, True),
    ("review", None, 0, False, None, True),
    ("review", None, 0, False, True, 1),
])
def test_invalid_evidence(values):
    with pytest.raises(ValueError):
        assess(*values)
