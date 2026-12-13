"""Protect the early lessons that are outside content_quality.audit's Stage 8+ scope."""
import ast
import json
from pathlib import Path

from backend.app.content import content_repo
from runner.app.main import ExecutionRequest, execute_local
from tools.content_quality import lesson_issues
from tools.lesson_markdown import fenced_blocks, public_markdown

CONTENT = Path(__file__).resolve().parents[2] / "content"


def test_early_answers_are_hidden_and_rubrics_do_not_contradict_them():
    failures = []
    for path in sorted(CONTENT.glob("*/*/metadata.json")):
        meta = json.loads(path.read_text())
        if meta.get("content_status") != "complete" or not meta["id"].startswith("backend-interview."):
            continue
        if not 1 <= meta["module_order"] <= 7:
            continue

        markdown = path.with_name("lesson.md").read_text()
        questions = json.loads(path.with_name("interview.json").read_text())
        for issue in lesson_issues(meta, markdown, questions):
            if issue["code"].startswith(("answer-", "rubric-")):
                failures.append((meta["id"], issue["detail"]))

        if not meta.get("has_task"):
            continue
        # Look beyond the task section. A worked example must not hand over
        # the graded implementation, even with different comments or spacing.
        answer = ast.parse((path.parent / "solution/main.py").read_text())
        definitions = {
            ast.dump(node) for node in answer.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        }
        for language, source, _ in fenced_blocks(public_markdown(markdown)):
            if language in {"py", "python"}:
                for item in ast.parse(source).body:
                    if ast.dump(item) in definitions:
                        failures.append((meta["id"], f"published solution: {item.name}"))

    assert not failures, failures


def test_functools_wraps_check_detects_lost_arguments_and_original_mutations():
    slug = "functools-wraps"
    reference = content_repo.solution_files(slug)["main.py"]
    tests = content_repo.hidden_tests(slug)

    def check(source, expected_exit):
        result = execute_local(ExecutionRequest(
            mode="check", files={"main.py": source}, tests=tests,
            command=["pytest", "-v", "--tb=short", "-p", "no:cacheprovider", "tests"],
        ))
        assert result["exit_code"] == expected_exit, result
        return {case["name"] for case in result["tests"] if case["status"] == "failed"}

    check(reference, 0)
    check(content_repo.starter_files(slug)["main.py"], 1)
    # A wrapper with one required argument passed when only add(2, right=3) ran.
    failed = check(reference.replace("*args", "first"), 1)
    assert {"test_two_positional_arguments", "test_no_arguments_and_marker_on_wrapper_only"} <= failed

    for mutation in ("function.traced = True", "function.__doc__ = None", "wrapper.__annotations__ = {}"):
        changed = reference.replace("return wrapper", f"{mutation}\n    return wrapper")
        assert "test_no_arguments_and_marker_on_wrapper_only" in check(changed, 1)
