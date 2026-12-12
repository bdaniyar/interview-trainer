"""Review trusted synthetic evidence for one capstone release."""

SECTIONS = ("contracts", "retrieval", "agent", "recovery", "observability", "artifacts")


def _nonnegative_integer(value):
    return type(value) is int and value >= 0


def _positive_cases(total, passing):
    return _nonnegative_integer(total) and total > 0 and _nonnegative_integer(passing) and passing <= total


def _all_confirmed(report, fields):
    return all(report.get(field) is True for field in fields)


def _passes(section, report, minimum_retrieval_bps):
    if section == "contracts":
        total, passed = report.get("total"), report.get("passed")
        return _positive_cases(total, passed) and passed == total
    if section == "retrieval":
        total, passed = report.get("cases"), report.get("passed")
        return (
            _positive_cases(total, passed) and total >= 30 and report.get("frozen") is True
            and passed * 10000 >= total * minimum_retrieval_bps
        )
    if section == "agent":
        cases = report.get("cases")
        return (
            _nonnegative_integer(cases) and cases >= 20 and report.get("frozen") is True
            and type(report.get("policy_violations")) is int and report["policy_violations"] == 0
            and type(report.get("duplicate_effects")) is int and report["duplicate_effects"] == 0
        )
    if section == "recovery":
        return _all_confirmed(report, ("restart_verified", "restored_with_acl", "rollback_verified"))
    if section == "observability":
        requests, concurrency = report.get("requests"), report.get("concurrency")
        return (
            _nonnegative_integer(requests) and requests >= 100
            and type(concurrency) is int and concurrency == 4
            and _all_confirmed(report, ("warm_cold_reported", "unknown_usage_preserved"))
        )
    return _all_confirmed(report, (
        "offline_ci", "secret_scan_passed", "adr", "runbook", "source_manifest", "blind_change",
    ))


def review_capstone(policy, evidence):
    if (
        not isinstance(policy, dict) or not isinstance(policy.get("release_id"), str)
        or not policy["release_id"].strip()
        or not _nonnegative_integer(policy.get("minimum_retrieval_bps"))
        or policy["minimum_retrieval_bps"] > 10000
    ):
        raise ValueError("invalid release gate policy")

    reports = evidence if isinstance(evidence, dict) else {}
    failed = []
    for section in SECTIONS:
        report = reports.get(section)
        if (
            not isinstance(report, dict) or report.get("release_id") != policy["release_id"]
            or not _passes(section, report, policy["minimum_retrieval_bps"])
        ):
            failed.append(section)

    return {"accepted": not failed, "failed_gates": failed}


if __name__ == "__main__":
    from public_demo import show

    show(review_capstone)
