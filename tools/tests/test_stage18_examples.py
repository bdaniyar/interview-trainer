"""Run the published, ungraded demos and the lesson challenges in temporary files."""

from pathlib import Path
import re

import pytest

from runner.app.main import ExecutionRequest, execute_local


ROOT = Path(__file__).resolve().parents[2] / "content" / "reliability"


@pytest.mark.parametrize(
    ("slug", "expected", "original", "mutation", "failure"),
    [
        ("pytest", "2 passed", "* 120", "* 121", "242 == 240"),
        ("fixtures", "1 passed", '== "pending"', '== "paid"', "test_record_starts_pending"),
        ("parametrization", "3 passed", ">= 1000", "> 1000", "at-threshold"),
        ("mocks", "retry 1", "side_effect=TimeoutError", 'return_value="mail-12"', "sent 1"),
        ("async-testing", "ready\ndone", "stop.set()", "pass", "TimeoutError"),
    ],
)
def test_learner_run_and_changed_condition(slug, expected, original, mutation, failure):
    lesson = ROOT / slug
    code = (lesson / "starter/main.py").read_text(encoding="utf-8")
    markdown = (lesson / "lesson.md").read_text(encoding="utf-8")
    example = re.findall(r"```python\n(.*?)```", markdown, re.DOTALL)[0]
    assert example in code

    def run(source):
        result = execute_local(ExecutionRequest(
            mode="run", files={"main.py": source}, command=["python", "main.py"]
        ))
        assert not result["timed_out"]
        return result["exit_code"], result["stdout"] + result["stderr"]

    status, output = run(code)
    assert status == 0 and expected in output, output
    status, output = run(code.replace(original, mutation))
    assert status != 0 and failure in output, output
