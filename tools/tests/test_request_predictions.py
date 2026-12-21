"""Run the public experiments behind the request and transaction diagrams."""

from pathlib import Path

import pytest

from runner.app.main import ExecutionRequest, execute_local
from tools.lesson_markdown import fenced_blocks, public_markdown, sections


@pytest.mark.parametrize(("lesson", "expected"), [
    ("s14-dependency-injection-with-depends", ["[1, 1] 1", "[2, 2] 2"]),
    ("s14-yield-dependencies", [
        "['open', 'handle', 'close', 'start 200', 'stream']",
        "['open', 'handle', 'close', 'start 409']",
    ]),
    ("s16-add-flush-commit-and-refresh", ["None", "1 []", "301 []", "302 []", "[302]"]),
])
def test_request_prediction(lesson, expected):
    content = Path(__file__).resolve().parents[2] / "content"
    path = content / f"stage-{lesson[1:3]}" / lesson / "lesson.md"
    practice = next(s.body for s in sections(path.read_text(encoding="utf-8")) if s.title == "Практика")
    source, = [code for lang, code, _ in fenced_blocks(public_markdown(practice)) if lang == "python"]
    result = execute_local(ExecutionRequest(
        mode="run", files={"demo.py": source}, command=["python", "demo.py"],
    ))
    assert result["exit_code"] == 0, result["stderr"]
    assert result["stdout"].splitlines() == expected
