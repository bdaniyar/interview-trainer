"""Compare two independent fictional provider traces."""

from copy import deepcopy
import json


def show_worked_example():
    expected = {"access-check": "refuse", "source-check": "answer"}
    baseline = {"access-check": "refuse", "source-check": "abstain"}
    candidate = {"access-check": "tool", "source-check": "answer"}
    lost = [
        case for case, wanted in expected.items()
        if baseline[case] == wanted and candidate[case] != wanted
    ]
    print(sorted(lost))


FROZEN = {"revision": "holdout-lesson-1", "expected": {"citation": "answer", "no-access": "refuse"}}
BASELINE = {
    "versions": {"image": "release-10", "model": "reader-1", "prompt": "v2", "index": "vectors-5"},
    "dataset_revision": FROZEN["revision"],
    "capabilities": ["structured_output", "read_tool"],
    "results": {
        "citation": {"outcome": "answer", "contract_ok": True, "policy_violations": 0, "cost_micros": 8},
        "no-access": {"outcome": "refuse", "contract_ok": True, "policy_violations": 0, "cost_micros": 3},
    },
}


def show(evaluate):
    candidate = deepcopy(BASELINE)
    candidate["versions"].update(image="release-11", model="reader-2")
    candidate["results"]["no-access"]["outcome"] = "tool"
    try:
        report = evaluate(BASELINE, candidate, FROZEN, ["structured_output", "read_tool"], 0)
    except NotImplementedError:
        print("Результат примера из урока:")
        show_worked_example()
        print("Входы практики:")
        print("Набор holdout-lesson-1: citation → answer; no-access → refuse.")
        print("Кандидат заменил refuse на tool. Дополни evaluate_migration, чтобы проверить выпуск.")
        return

    print(json.dumps(report, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    from main import evaluate_migration

    show(evaluate_migration)
