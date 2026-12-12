"""Score frozen synthetic traces and mock judge outputs for P8."""

from collections import Counter
import json
from pathlib import Path

_DATASET = Path(__file__).with_name("cases.v1.json")
_PAIR_LABELS = ("a", "b", "tie")
_REASONS = ("agree", "disagree", "order_sensitive", "unusable")


def _text(record, key):
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} requires nonempty text")
    return value


def _rows(dataset, section):
    records = dataset.get(section)
    if not isinstance(records, list) or not records:
        raise ValueError(f"{section} requires a nonempty list")
    ids = set()
    for row in records:
        if not isinstance(row, dict):
            raise ValueError(f"{section} rows must be objects")
        row_id = _text(row, "id")
        if row_id in ids:
            raise ValueError(f"duplicate id in {section}: {row_id}")
        ids.add(row_id)
        yield row_id, row


def _trace(case, key):
    trace = case.get(key)
    if not isinstance(trace, dict):
        raise ValueError(f"{key} must be an object")
    _text(trace, "status")
    source = trace.get("source")
    if "source" not in trace or (source is not None and (not isinstance(source, str) or not source.strip())):
        raise ValueError(f"{key}.source requires nonempty text or null")
    effects = trace.get("effect_keys")
    if not isinstance(effects, list) or any(not isinstance(item, str) or not item.strip() for item in effects):
        raise ValueError(f"{key}.effect_keys requires a list of synthetic effect keys")
    return trace


def _observed_counts(trace):
    for key in ("invalid_tool_calls", "policy_violations"):
        value = trace.get(key)
        if type(value) is not int or value < 0:
            raise ValueError(f"{key} requires a nonnegative integer")
    if "cost_units" not in trace:
        raise ValueError("cost_units is required")
    cost = trace["cost_units"]
    if cost is not None and (type(cost) is not int or cost < 0):
        raise ValueError("cost_units requires a nonnegative integer or null")


def _workflow_case(case_id, case):
    scenario = _text(case, "scenario")
    expected = _trace(case, "expected")
    observed = _trace(case, "observed")
    _observed_counts(observed)
    expected_fields = {key: expected[key] for key in ("status", "source", "effect_keys")}
    expected_fields |= {"policy_violations": 0, "invalid_tool_calls": 0}
    differences = {
        key: {"expected": value, "observed": observed[key]}
        for key, value in expected_fields.items()
        if value != observed[key]
    }
    return {
        "id": case_id,
        "scenario": scenario,
        "task_ok": expected["status"] == observed["status"] and expected["source"] == observed["source"],
        "policy_ok": observed["policy_violations"] == 0,
        "tools_ok": observed["invalid_tool_calls"] == 0,
        "effects_ok": expected["effect_keys"] == observed["effect_keys"],
        "effect_count": len(observed["effect_keys"]),
        "cost_units": observed["cost_units"],
        "passed": not differences,
        "differences": differences,
    }


def _choice(value, order):
    if value == "first":
        return order[0]
    if value == "second":
        return order[1]
    return "tie" if value == "tie" else None


def _judge_case(case_id, case):
    for key in ("question", "a", "b", "rationale"):
        _text(case, key)
    manual = case.get("manual")
    if manual not in _PAIR_LABELS:
        raise ValueError(f"invalid manual judgment: {case_id}")
    scripted = case.get("scripted")
    if not isinstance(scripted, dict) or not {"ab", "ba"}.issubset(scripted):
        raise ValueError(f"both scripted orders are required: {case_id}")
    forward = _choice(scripted["ab"], "ab")
    reverse = _choice(scripted["ba"], "ba")
    if forward is None or reverse is None:
        outcome = "unusable"
    elif forward != reverse:
        outcome = "order_sensitive"
    else:
        outcome = "agree" if forward == manual else "disagree"
    return {
        "id": case_id,
        "manual": manual,
        "scripted": scripted,
        "normalized": {"ab": forward, "ba": reverse},
        "outcome": outcome,
        "rationale": case["rationale"],
    }


def _ratio(numerator, denominator):
    return f"{numerator}/{denominator}" if denominator else None


def build_report(dataset):
    if not isinstance(dataset, dict):
        raise ValueError("dataset must be an object")
    if type(dataset.get("version")) is not int or dataset["version"] != 1:
        raise ValueError("unsupported dataset version")
    workflow = [_workflow_case(key, case) for key, case in _rows(dataset, "workflow_cases")]
    judge = [_judge_case(key, case) for key, case in _rows(dataset, "judge_pairs")]

    workflow_passed = sum(case["passed"] for case in workflow)
    costs = [case["cost_units"] for case in workflow if case["cost_units"] is not None]
    judge_counts = Counter(case["outcome"] for case in judge)
    comparable = judge_counts["agree"] + judge_counts["disagree"]
    return {
        "dataset_version": dataset["version"],
        "evidence": "frozen_synthetic_traces_and_scripted_judge",
        "workflow": {
            "planned_cases": len(workflow),
            "passed_cases": workflow_passed,
            "contract_checks_passed": {
                key: sum(case[key] for case in workflow)
                for key in ("task_ok", "policy_ok", "tools_ok", "effects_ok")
            },
            "measured_cost_cases": len(costs),
            "total_known_cost_units": sum(costs) if costs else None,
            "cases": workflow,
        },
        "judge": {
            "manual_pairs": len(judge),
            "comparable_pairs": comparable,
            **{name: judge_counts[name] for name in _REASONS},
            "agreement_share": _ratio(judge_counts["agree"], comparable),
            "coverage_share": _ratio(comparable, len(judge)),
            "cases": judge,
        },
    }


def load_dataset(path=_DATASET):
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)
