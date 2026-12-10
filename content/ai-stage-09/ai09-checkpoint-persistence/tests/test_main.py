import json

import pytest

from main import plan_resume


def _payload(next_node="answer", evidence_ids=None, state_version=1):
    return {
        "state_version": state_version,
        "next_node": next_node,
        "state": {"evidence_ids": ["doc-9"] if evidence_ids is None else evidence_ids},
    }


@pytest.mark.parametrize(
    ("next_node", "evidence_ids", "status"),
    [
        ("answer", ["doc-9", "doc-3", "doc-9"], "resume"),
        ("answer", [], "resume"),
        (None, ["doc-4"], "done"),
    ],
    ids=["resume-preserves-order-and-repeats", "empty-evidence", "finished-is-done"],
)
def test_checkpoint_preserves_progress(next_node, evidence_ids, status):
    key = ("nina", "run-3")
    store = {key: json.dumps(_payload(next_node, evidence_ids))}
    original = dict(store)

    result = plan_resume(store, *key)

    assert result == {
        "status": status,
        "state_version": 1,
        "next_node": next_node,
        "evidence_ids": evidence_ids,
    }
    assert store == original


class _ScopedView(dict):
    def __init__(self, entries, allowed_key):
        super().__init__(entries)
        self.allowed_key = allowed_key

    def get(self, key, default=None):
        assert key == self.allowed_key
        return super().get(key, default)

    def __getitem__(self, key):
        assert key == self.allowed_key
        return super().__getitem__(key)

    def __contains__(self, key):
        assert key == self.allowed_key
        return super().__contains__(key)

    def __iter__(self):
        raise AssertionError("Scope lookup must not enumerate checkpoints")

    def keys(self):
        raise AssertionError("Scope lookup must not enumerate checkpoints")

    def items(self):
        raise AssertionError("Scope lookup must not enumerate checkpoints")

    def values(self):
        raise AssertionError("Scope lookup must not enumerate checkpoints")


@pytest.mark.parametrize(
    "actor", ["leila", "other"], ids=["missing-thread", "foreign-thread"]
)
def test_unavailable_does_not_read_other_checkpoints(actor):
    requested = (actor, "same")
    saved = ("leila", "different") if actor == "leila" else ("leila", "same")
    store = _ScopedView({saved: "{invalid"}, requested)

    assert plan_resume(store, *requested) == {"status": "unavailable"}


def test_equal_thread_ids_are_separate_by_owner():
    owner_a = ("leila", "same")
    owner_b = ("timur", "same")
    store = _ScopedView(
        {
            owner_a: json.dumps(_payload(evidence_ids=["owned-doc"])),
            owner_b: json.dumps(_payload(evidence_ids=["foreign-doc"])),
        },
        owner_a,
    )

    assert plan_resume(store, *owner_a) == {
        "status": "resume",
        "state_version": 1,
        "next_node": "answer",
        "evidence_ids": ["owned-doc"],
    }


@pytest.mark.parametrize(
    "serialized",
    [
        "{broken",
        "[]",
        json.dumps(_payload(state_version=2)),
        json.dumps(_payload(state_version=True)),
        json.dumps(_payload(next_node="retrieve")),
        json.dumps({"state_version": 1, "state": {"evidence_ids": []}}),
        json.dumps({"state_version": 1, "next_node": "answer", "state": []}),
        json.dumps({"state_version": 1, "next_node": "answer", "state": {}}),
        json.dumps(_payload(evidence_ids="doc-9")),
        json.dumps(_payload(evidence_ids=["doc-9", 4])),
    ],
    ids=[
        "broken-json", "wrong-shape", "future-version", "bool-version", "unexpected-node",
        "missing-next", "wrong-state-shape", "missing-evidence", "string-evidence", "mixed-evidence",
    ],
)
def test_invalid_checkpoint_returns_no_state(serialized):
    key = ("leila", "run-1")
    store = {key: serialized}

    assert plan_resume(store, *key) == {"status": "invalid"}
    assert store == {key: serialized}
