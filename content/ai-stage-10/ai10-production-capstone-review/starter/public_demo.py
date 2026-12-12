"""Inspect a coarsened evidence pack for a local-only release."""

import json


def show_worked_example():
    passed, cases = 26, 30
    minimum_bps = 8700
    passes = passed * 10_000 >= minimum_bps * cases
    print(passes)


POLICY = {"release_id": "lesson-release-5", "minimum_retrieval_bps": 9000}
DETAILS = {
    "contracts": {"total": 17, "passed": 17},
    "retrieval": {"cases": 30, "passed": 27, "frozen": True},
    "agent": {"cases": 20, "policy_violations": 1, "duplicate_effects": 0, "frozen": True},
    "recovery": {"restart_verified": True, "restored_with_acl": True, "rollback_verified": True},
    "observability": {"requests": 100, "concurrency": 4, "warm_cold_reported": True, "unknown_usage_preserved": True},
    "artifacts": {"offline_ci": True, "secret_scan_passed": True, "adr": True, "runbook": True,
                  "source_manifest": True, "blind_change": True},
}
REPORTS = {name: {"release_id": POLICY["release_id"], **details} for name, details in DETAILS.items()}


def show(review):
    try:
        report = review(POLICY, REPORTS)
    except NotImplementedError:
        print("Результат примера из урока:")
        show_worked_example()
        print("Входы практики:")
        print("Все контрактные тесты зелёные, но в проверке сценариев агента есть одно нарушение.")
        print("Дополни review_capstone, чтобы получить решение о сдаче.")
        return

    print(json.dumps(report, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    from main import review_capstone

    show(review_capstone)
