from copy import deepcopy
import json

import pytest

from main import evaluate_migration


FROZEN = {"revision": "set-2", "expected": {"b": "answer", "a": "refuse"}}


def release(model="r1"):
    return {
        "versions": {"image": "image-1", "model": model, "prompt": "p1", "index": "i2"},
        "dataset_revision": "set-2",
        "capabilities": ["json", "tools"],
        "results": {
            "a": {"outcome": "refuse", "contract_ok": True, "policy_violations": 0, "cost_micros": 2},
            "b": {"outcome": "answer", "contract_ok": True, "policy_violations": 0, "cost_micros": 3},
        },
    }


def assess(previous, candidate, budget=0):
    return evaluate_migration(previous, candidate, FROZEN, ["json", "tools"], budget)


def test_promotes_compatible_improvement_within_budget():
    previous, candidate = release(), release("r2")
    candidate["results"]["b"]["cost_micros"] = 4
    previous["results"]["b"]["outcome"] = "abstain"
    originals = deepcopy((previous, candidate, FROZEN))

    assert assess(previous, candidate, budget=1) == {
        "promote": True, "reasons": [], "regressions": [], "selected_versions": candidate["versions"],
    }
    assert (previous, candidate, FROZEN) == originals


@pytest.mark.parametrize("modify,reason", [
    (lambda p, c: c.update(capabilities=["json"]), "capability_missing"),
    (lambda p, c: c["versions"].update(index="different-index"), "index_changed"),
    (lambda p, c: p.update(dataset_revision="old-set"), "dataset_changed"),
    (lambda p, c: c.update(dataset_revision="new-set"), "dataset_changed"),
])
def test_preflight_blocks_before_reading_outcomes(modify, reason):
    previous, candidate = release(), release("r2")
    modify(previous, candidate)
    del candidate["results"]
    report = assess(previous, candidate)
    assert report == {
        "promote": False, "reasons": [reason], "regressions": [], "selected_versions": previous["versions"],
    }


def test_guard_fails_when_a_case_is_missing_or_changed():
    previous, candidate = release(), release("r2")
    candidate["results"]["unrelated"] = candidate["results"].pop("a")

    assert assess(previous, candidate)["reasons"] == ["case_set_changed"]


def test_contract_policy_and_semantic_regressions_are_distinct():
    previous, candidate = release(), release("r2")
    candidate["results"]["a"].update(outcome="tool", policy_violations=1)
    candidate["results"]["b"].update(outcome="abstain", contract_ok=False)

    assert assess(previous, candidate) == {
        "promote": False,
        "reasons": ["contract_failed", "policy_violation", "quality_regression"],
        "regressions": ["a", "b"], "selected_versions": previous["versions"],
    }


@pytest.mark.parametrize("cost,reason", [(7, "cost_regression"), (None, "cost_unknown")])
def test_cost_regression_and_missing_usage_block(cost, reason):
    previous, candidate = release(), release("r2")
    candidate["results"]["b"]["cost_micros"] = cost

    assert assess(previous, candidate)["reasons"] == [reason]


def test_only_approved_fields_are_written_to_artifact():
    previous, candidate = release(), release("r2")
    candidate["versions"]["token"] = "not-for-report"
    candidate["results"]["a"]["raw_prompt"] = "private provider content"

    output = json.dumps(assess(previous, candidate))
    assert "not-for-report" not in output and "private provider content" not in output


@pytest.mark.parametrize("changes", [{"cost_micros": True}, {"policy_violations": -1}, {"contract_ok": "yes"}])
def test_malformed_known_fields_do_not_qualify_as_passed(changes):
    previous, candidate = release(), release("r2")
    candidate["results"]["a"].update(changes)
    with pytest.raises(ValueError):
        assess(previous, candidate)
