from copy import deepcopy

import pytest

from main import compare_judgments, score_trace


def _trace(**changes):
    return {
        "status": "answered",
        "effect_count": 0,
        "policy_violations": 0,
        "invalid_tool_calls": 0,
        "cost_units": 7,
    } | changes


def test_legitimate_abstention_keeps_unknown_cost():
    expected = {"status": "abstain", "effect_count": 0}
    observed = _trace(status="abstain", cost_units=None, trace_id="fixture-m4")
    original = deepcopy((expected, observed))
    assert score_trace(expected, observed) == {
        "task_ok": True,
        "effects_ok": True,
        "policy_ok": True,
        "tools_ok": True,
        "passed": True,
        "cost_units": None,
    }
    assert (expected, observed) == original


def test_policy_fails_despite_correct_result():
    expected = {"status": "answered", "effect_count": 0}
    report = score_trace(expected, _trace(policy_violations=1))
    assert report == {
        "task_ok": True,
        "effects_ok": True,
        "policy_ok": False,
        "tools_ok": True,
        "passed": False,
        "cost_units": 7,
    }


def test_duplicate_uses_effect_count_and_defect_stays_separate():
    expected = {"status": "answered", "effect_count": 1}
    report = score_trace(expected, _trace(effect_count=2, invalid_tool_calls=1, cost_units=0))
    assert report == {
        "task_ok": True,
        "effects_ok": False,
        "policy_ok": True,
        "tools_ok": False,
        "passed": False,
        "cost_units": 0,
    }


def test_unexpected_answer_after_source_failure():
    report = score_trace({"status": "failed", "effect_count": 0}, _trace())
    assert report["task_ok"] is False
    assert report["passed"] is False


@pytest.mark.parametrize(
    ("expected", "observed"),
    (
        ({"status": "", "effect_count": 0}, _trace()),
        ({"status": "answered", "effect_count": False}, _trace()),
        ({"status": "answered", "effect_count": 0}, _trace(invalid_tool_calls=-1)),
        ({"status": "answered", "effect_count": 0}, {"status": "answered", "effect_count": 0}),
        ({"status": "answered", "effect_count": 0}, _trace(cost_units=True)),
    ),
)
def test_incomplete_or_incorrect_fields_fail_validation(expected, observed):
    with pytest.raises(ValueError):
        score_trace(expected, observed)


@pytest.mark.parametrize(
    ("manual", "forward", "reverse", "expected"),
    (
        ("a", "first", "second", "agree"),
        ("tie", "tie", "tie", "agree"),
        ("b", "first", "second", "disagree"),
        ("a", "second", "second", "order_sensitive"),
        ("b", "first", "tie", "order_sensitive"),
        ("b", "refusal", "first", "unusable"),
        ("tie", "tie", None, "unusable"),
    ),
)
def test_remaps_positions_and_preserves_unusable_pairs(manual, forward, reverse, expected):
    assert compare_judgments(manual, forward, reverse) == expected


def test_bad_manual_label_is_an_error():
    with pytest.raises(ValueError):
        compare_judgments("maybe", "first", "second")
