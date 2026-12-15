"""Check Stage 27's Run examples and independent variations without awarding XP."""

from pathlib import Path
import re

import pytest

from runner.app.main import ExecutionRequest, execute_local


@pytest.mark.parametrize(
    ("slug", "original", "variation", "expected"),
    [
        (
            "package-design",
            '[("A", "7"), ("A", 7), ("A", 7), ("B", 7)]',
            '[("K", 7), ("K", 8), ("K", 7)]',
            "201 0 1\n409 0 1\n200 0 1",
        ),
        (
            "architecture-basics",
            "[(7, True), (8, False)]",
            "[(42, False), (43, True)]",
            "42 [42] [42]\nbefore commit\n43 [42] [42]",
        ),
        (
            "dependency-injection",
            'queued.placed("booking-8")',
            'local.placed("booking-9")',
            "[{'booking_id': 'booking-7'}] []\n"
            "[{'booking_id': 'booking-7'}, {'booking_id': 'booking-9'}] []",
        ),
    ],
)
def test_booking_pattern(slug, original, variation, expected):
    folder = Path(__file__).resolve().parents[2] / "content/reliability" / slug
    source = (folder / "starter/main.py").read_text(encoding="utf-8")
    lesson = (folder / "lesson.md").read_text(encoding="utf-8")
    assert re.findall(r"```python\n(.*?)```", lesson, re.S)[0] in source
    output = re.findall(r"```text\n(.*?)```", lesson, re.S)[0].strip()
    assert original in source
    for code, target in [(source, output), (source.replace(original, variation), expected)]:
        result = execute_local(
            ExecutionRequest(mode="run", command=["python", "main.py"], files={"main.py": code})
        )
        assert result["exit_code"] == 0, result["stderr"]
        assert result["stdout"].strip() == target
