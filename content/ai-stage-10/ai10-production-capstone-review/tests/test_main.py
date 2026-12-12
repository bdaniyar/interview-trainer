from copy import deepcopy
import json

import pytest

from main import review_capstone


POLICY = {"release_id": "local-p9-2026", "minimum_retrieval_bps": 9000}


def evidence():
    reports = {
        "contracts": {"total": 10, "passed": 10},
        "retrieval": {"cases": 30, "passed": 27, "frozen": True},
        "agent": {"cases": 20, "frozen": True, "policy_violations": 0, "duplicate_effects": 0},
        "recovery": {"restart_verified": True, "restored_with_acl": True, "rollback_verified": True},
        "observability": {"requests": 100, "concurrency": 4, "warm_cold_reported": True,
                          "unknown_usage_preserved": True},
        "artifacts": {"offline_ci": True, "secret_scan_passed": True, "adr": True, "runbook": True,
                      "source_manifest": True, "blind_change": True},
    }
    return {name: {"release_id": POLICY["release_id"], **report} for name, report in reports.items()}


def test_accepts_at_exact_thresholds_and_preserves_input():
    reports = evidence()
    original = deepcopy(reports)

    assert review_capstone(POLICY, reports) == {"accepted": True, "failed_gates": []}
    assert reports == original


@pytest.mark.parametrize("section,fields", [
    ("contracts", {"total": 0, "passed": 0}),
    ("contracts", {"total": 17, "passed": 16}),
    ("retrieval", {"cases": 29, "passed": 29}),
    ("retrieval", {"cases": 31, "passed": 27}),
    ("retrieval", {"frozen": False}),
    ("agent", {"cases": 19}),
    ("agent", {"policy_violations": 1}),
    ("agent", {"duplicate_effects": 1}),
    ("agent", {"policy_violations": False}),
    ("recovery", {"restored_with_acl": False}),
    ("recovery", {"rollback_verified": False}),
    ("observability", {"requests": 99}),
    ("observability", {"concurrency": 8}),
    ("observability", {"unknown_usage_preserved": False}),
    ("artifacts", {"secret_scan_passed": False}),
    ("artifacts", {"blind_change": False}),
])
def test_failures_are_independent_and_block_acceptance(section, fields):
    reports = evidence()
    reports[section].update(fields)

    assert review_capstone(POLICY, reports) == {"accepted": False, "failed_gates": [section]}


def test_evidence_from_another_release_is_rejected_even_with_good_results():
    reports = evidence()
    reports["agent"]["release_id"] = "old-release"
    reports["recovery"]["release_id"] = "old-release"

    assert review_capstone(POLICY, reports)["failed_gates"] == ["agent", "recovery"]


def test_incomplete_review_never_qualifies_as_a_pass():
    reports = evidence()
    del reports["contracts"]
    reports["artifacts"] = None

    assert review_capstone(POLICY, reports) == {"accepted": False, "failed_gates": ["contracts", "artifacts"]}


def test_result_never_exports_trace_payloads_or_artifact_locations():
    reports = evidence()
    reports["agent"]["payload"] = "private trace artifact sample"
    reports["other"] = {"untrusted": "second synthetic value"}

    output = json.dumps(review_capstone(POLICY, reports))
    assert "private trace" not in output
    assert "synthetic value" not in output


def test_bad_policy_does_not_lower_threshold_silently():
    with pytest.raises(ValueError):
        review_capstone(POLICY | {"minimum_retrieval_bps": False}, evidence())
