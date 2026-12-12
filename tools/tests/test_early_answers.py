"""Protect the early lessons that are outside content_quality.audit's Stage 8+ scope."""
import ast
import json
from pathlib import Path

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
