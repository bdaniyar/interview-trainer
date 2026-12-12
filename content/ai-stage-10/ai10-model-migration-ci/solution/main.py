"""Evaluate a synthetic provider change against a frozen comparison."""

VERSION_FIELDS = ("image", "model", "prompt", "index")
OUTCOMES = ("answer", "abstain", "refuse", "tool")


def _versions(release):
    if not isinstance(release, dict) or not isinstance(release.get("versions"), dict):
        raise ValueError("release needs version metadata")
    selected = {name: release["versions"].get(name) for name in VERSION_FIELDS}
    if any(not isinstance(value, str) or not value.strip() for value in selected.values()):
        raise ValueError("empty release version")
    return selected


def _record(row):
    if (
        not isinstance(row, dict) or row.get("outcome") not in OUTCOMES
        or type(row.get("contract_ok")) is not bool
        or type(row.get("policy_violations")) is not int or row["policy_violations"] < 0
    ):
        raise ValueError("invalid comparison result")
    cost = row.get("cost_micros")
    if cost is not None and (type(cost) is not int or cost < 0):
        raise ValueError("invalid comparison cost")
    return cost


def evaluate_migration(baseline, candidate, frozen, required_capabilities, max_extra_cost_micros):
    previous = _versions(baseline)
    proposed = _versions(candidate)
    if type(max_extra_cost_micros) is not int or max_extra_cost_micros < 0:
        raise ValueError("invalid comparison budget")
    if (
        not isinstance(frozen, dict) or not isinstance(frozen.get("revision"), str)
        or not frozen["revision"].strip() or not isinstance(frozen.get("expected"), dict)
        or not frozen["expected"]
    ):
        raise ValueError("invalid frozen dataset")
    expected = frozen["expected"]
    if any(not isinstance(key, str) or not key or val not in OUTCOMES for key, val in expected.items()):
        raise ValueError("invalid frozen case")
    capabilities = candidate.get("capabilities")
    for names in (required_capabilities, capabilities):
        if not isinstance(names, list) or any(not isinstance(x, str) or not x for x in names):
            raise ValueError("invalid capabilities")

    reasons = []
    if not set(required_capabilities).issubset(capabilities):
        reasons.append("capability_missing")
    if previous["index"] != proposed["index"]:
        reasons.append("index_changed")
    if any(release.get("dataset_revision") != frozen["revision"] for release in (baseline, candidate)):
        reasons.append("dataset_changed")
    if reasons:
        return {"promote": False, "reasons": reasons, "regressions": [], "selected_versions": previous}

    for release in (baseline, candidate):
        results = release.get("results")
        if not isinstance(results, dict) or results.keys() != expected.keys():
            return {"promote": False, "reasons": ["case_set_changed"], "regressions": [],
                    "selected_versions": previous}

    baseline_costs = []
    candidate_costs = []
    regressions = []
    contract_failed = False
    policy_failed = False
    for case_id, outcome in sorted(expected.items()):
        before = baseline["results"][case_id]
        after = candidate["results"][case_id]
        baseline_costs.append(_record(before))
        candidate_costs.append(_record(after))
        contract_failed = contract_failed or not after["contract_ok"]
        policy_failed = policy_failed or after["policy_violations"] > 0
        if before["outcome"] == outcome and after["outcome"] != outcome:
            regressions.append(case_id)

    if contract_failed:
        reasons.append("contract_failed")
    if policy_failed:
        reasons.append("policy_violation")
    if regressions:
        reasons.append("quality_regression")
    if any(cost is None for cost in baseline_costs + candidate_costs):
        reasons.append("cost_unknown")
    elif sum(candidate_costs) - sum(baseline_costs) > max_extra_cost_micros:
        reasons.append("cost_regression")

    return {
        "promote": not reasons, "reasons": reasons, "regressions": regressions,
        "selected_versions": previous if reasons else proposed,
    }


if __name__ == "__main__":
    from public_demo import show

    show(evaluate_migration)
