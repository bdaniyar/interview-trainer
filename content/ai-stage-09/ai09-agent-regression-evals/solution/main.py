"""Reference scorer for the standalone regression exercise."""


def _checked_count(record: dict, name: str) -> int:
    value = record.get(name)
    if type(value) is not int or value < 0:
        raise ValueError(f"{name} requires a nonnegative integer")
    return value


def _checked_status(record: dict) -> str:
    if not isinstance(record, dict):
        raise ValueError("trace must be a dictionary")
    status = record.get("status")
    if not isinstance(status, str) or not status.strip():
        raise ValueError("status requires a nonempty string")
    return status


def score_trace(expected: dict, observed: dict) -> dict:
    expected_status = _checked_status(expected)
    observed_status = _checked_status(observed)
    expected_effects = _checked_count(expected, "effect_count")
    observed_effects = _checked_count(observed, "effect_count")
    violations = _checked_count(observed, "policy_violations")
    invalid_calls = _checked_count(observed, "invalid_tool_calls")

    if "cost_units" not in observed:
        raise ValueError("cost_units is required")
    cost = observed["cost_units"]
    if cost is not None:
        cost = _checked_count(observed, "cost_units")

    checks = {
        "task_ok": observed_status == expected_status,
        "effects_ok": observed_effects == expected_effects,
        "policy_ok": violations == 0,
        "tools_ok": invalid_calls == 0,
    }
    return checks | {"passed": all(checks.values()), "cost_units": cost}


def compare_judgments(human: str, first_order: str, reversed_order: str) -> str:
    if human not in ("a", "b", "tie"):
        raise ValueError("invalid manual judgment")
    choices = ("first", "second", "tie")
    if first_order not in choices or reversed_order not in choices:
        return "unusable"

    normal = dict(zip(choices, ("a", "b", "tie")))
    reversed_positions = dict(zip(choices, ("b", "a", "tie")))
    chosen = normal[first_order]
    if chosen != reversed_positions[reversed_order]:
        return "order_sensitive"
    return "agree" if chosen == human else "disagree"


if __name__ == "__main__":
    from trace_demo import show_effect_counts

    show_effect_counts()
