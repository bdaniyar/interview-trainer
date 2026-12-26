"""Keep the prediction demo independent of the graded task and of stored drafts."""
import pytest

from backend.app.content import content_repo
from runner.app.main import ExecutionRequest, execute_local


@pytest.mark.parametrize(("slug", "output"), [
    ("s13-rbac-and-permissions", "403 []\n403 []\n204 ['C']"),
    ("s19-ttl-and-expiration", "остаток 60 с\nостаток 0 с\nбез срока\nнет ключа"),
    ("s19-cache-aside", "available 1\navailable 1\nsold 2"),
])
def test_example_matches_visible_program_and_folded_output(slug, output):
    _, directory = content_repo.lesson_dir(slug)
    markdown = (directory / "lesson.md").read_text()
    code = (directory / "example.py").read_text()
    before, after = markdown.split(output, 1)
    assert code in before
    assert before.rfind("<details>") > before.rfind("</details>")
    assert "</details>" in after
    files = content_repo.starter_files(slug)
    result = execute_local(ExecutionRequest(
        mode="run",
        files={**files, "example.py": code},
        command=["python", "example.py"],
    ))
    assert result["exit_code"] == 0 and result["stdout"].strip() == output, result


def failures(slug, source):
    result = execute_local(ExecutionRequest(
        mode="check",
        files={"main.py": source},
        tests=content_repo.hidden_tests(slug),
        command=["pytest", "-v", "--tb=short", "-p", "no:cacheprovider", "tests"],
    ))
    failed = {case["name"] for case in result["tests"] if case["status"] == "failed"}
    assert result["tests_total"] > 0 and result["exit_code"] == int(bool(failed)), result
    assert result["tests_passed"] + len(failed) == result["tests_total"], result
    return failed


@pytest.mark.parametrize(("slug", "correct", "mistake", "test"), [
    ("s13-rbac-and-permissions", "role = memberships.get(team)",
     'role = "editor" if "editor" in memberships.values() else memberships.get(team)',
     "test_rights_are_scoped_to_the_note"),
    ("s19-ttl-and-expiration", "xx=True, keepttl=True", "keepttl=True",
     "test_missing_invite_is_not_recreated"),
    ("s19-cache-aside", "if cached is not None:", "if cached:", "test_zero_is_a_valid_hit"),
])
def test_grading_distinguishes_broken_and_working_code(slug, correct, mistake, test):
    starter = content_repo.starter_files(slug)["main.py"]
    assert failures(slug, starter)
    reference = content_repo.solution_files(slug)["main.py"]
    assert not failures(slug, reference)
    assert reference.count(correct) == 1
    assert test in failures(slug, reference.replace(correct, mistake))
