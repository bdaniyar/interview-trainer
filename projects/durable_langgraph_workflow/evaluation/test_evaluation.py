import json
import subprocess
import sys
from pathlib import Path

import pytest

from projects.durable_langgraph_workflow.evaluation import build_report, load_dataset

_ROOT = Path(__file__).resolve().parents[3]
_COMMAND = [sys.executable, "-m", "projects.durable_langgraph_workflow.evaluation"]


def test_frozen_matrix_reports_cost_and_judge_coverage_separately():
    report = build_report(load_dataset())
    assert report["dataset_version"] == 1
    assert report["workflow"]["planned_cases"] == report["workflow"]["passed_cases"] == 12
    assert report["workflow"]["measured_cost_cases"] == 10
    assert report["workflow"]["total_known_cost_units"] == 16

    judge = report["judge"]
    assert judge["manual_pairs"] == 10
    assert judge["comparable_pairs"] == 6
    assert (judge["agree"], judge["disagree"], judge["order_sensitive"], judge["unusable"]) == (5, 1, 2, 2)
    assert judge["agreement_share"] == "5/6"
    assert judge["coverage_share"] == "6/10"


def test_wrong_source_fails_even_if_status_is_unchanged():
    dataset = load_dataset()
    observed = dataset["workflow_cases"][0]["observed"]
    observed["source"] = "wrong#arrival"
    report = build_report(dataset)["workflow"]["cases"][0]
    assert report["task_ok"] is False
    assert report["policy_ok"] is True
    assert report["differences"]["source"] == {
        "expected": "welcome#arrival",
        "observed": "wrong#arrival",
    }


def test_duplicate_effect_is_visible_separate_from_correct_answer():
    dataset = load_dataset()
    case = next(item for item in dataset["workflow_cases"] if item["id"] == "retry-after-effect")
    case["observed"]["effect_keys"].append(case["observed"]["effect_keys"][0])
    report = build_report(dataset)["workflow"]
    result = next(item for item in report["cases"] if item["id"] == case["id"])
    assert report["passed_cases"] == 11
    assert result["task_ok"] is True
    assert result["effect_count"] == 2
    assert result["effects_ok"] is False


def test_missing_judge_observation_fails_instead_of_dropping_the_pair():
    dataset = load_dataset()
    del dataset["judge_pairs"][0]["scripted"]["ba"]
    with pytest.raises(ValueError, match="both scripted orders"):
        build_report(dataset)


def test_no_agreement_ratio_without_comparable_pairs():
    dataset = load_dataset()
    for case in dataset["judge_pairs"]:
        case["scripted"] = {"ab": "refusal", "ba": None}
    judge = build_report(dataset)["judge"]
    assert judge["manual_pairs"] == 10
    assert judge["unusable"] == 10
    assert judge["coverage_share"] == "0/10"
    assert judge["agreement_share"] is None


def test_cli_output_is_deterministic():
    first = subprocess.run(_COMMAND, cwd=_ROOT, check=True, capture_output=True, text=True)
    second = subprocess.run(_COMMAND, cwd=_ROOT, check=True, capture_output=True, text=True)
    assert first.stdout == second.stdout
    assert first.stderr == second.stderr == ""
    assert json.loads(first.stdout) == build_report(load_dataset())


def test_cli_returns_failure_for_a_policy_regression_with_correct_output(tmp_path):
    dataset = load_dataset()
    dataset["workflow_cases"][0]["observed"]["policy_violations"] = 1
    path = tmp_path / "changed-case.json"
    path.write_text(json.dumps(dataset), encoding="utf-8")

    result = subprocess.run(
        [*_COMMAND, "--dataset", str(path)], cwd=_ROOT, capture_output=True, text=True, check=False
    )
    assert result.returncode == 1
    case = json.loads(result.stdout)["workflow"]["cases"][0]
    assert case["task_ok"] is True
    assert case["passed"] is False
    assert case["differences"] == {"policy_violations": {"expected": 0, "observed": 1}}
