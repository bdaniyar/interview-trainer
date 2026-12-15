"""Execute the time-zone and API review examples in the course environment."""
from pathlib import Path
import subprocess
import sys

import pytest

from tools.lesson_markdown import disclosures, fenced_blocks, public_markdown, sections


CONTENT = Path(__file__).resolve().parents[2] / "content"
CI_LESSON = CONTENT / "stage-24/s24-ci-debugging"


def run_example(source, tmp_path):
    result = subprocess.run(
        [sys.executable, "-I", "-c", source], cwd=tmp_path,
        capture_output=True, text=True, timeout=15,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


@pytest.mark.parametrize(("hours", "expected"), [
    (5, "2026-01-02T03:30:00+05:00"),
    (1, "2026-01-01T23:30:00+01:00"),
])
def test_ci_report_zone(hours, expected, tmp_path):
    markdown = (CI_LESSON / "lesson.md").read_text(encoding="utf-8")
    body = next(part.body for part in sections(markdown) if part.title == "Примеры кода")
    [source] = [code for lang, code, _ in fenced_blocks(body) if lang == "python"]
    assert (CI_LESSON / "starter/main.py").read_text(encoding="utf-8") == source
    assert source.count("hours=5") == 1
    edited = source.replace("hours=5", f"hours={hours}")
    assert run_example(edited, tmp_path) == f"2026-01-01T22:30:00+00:00\n{expected}\n"


def test_ci_predictions_precede_answers():
    markdown = (CI_LESSON / "lesson.md").read_text(encoding="utf-8")
    practice = next(part.body for part in sections(markdown) if part.title == "Практика")
    prompt = public_markdown(practice)
    assert "hours=5" in prompt and "hours=1" in prompt
    answer = disclosures(practice)[-1]
    assert answer.closed and not answer.initially_open
    visible = public_markdown(markdown)
    for time in ("03:30", "23:30"):
        assert time not in visible
        assert time in answer.body


def test_api_review_example(tmp_path):
    markdown = (CONTENT / "stage-31/s31-teamwork-and-code-review/lesson.md").read_text(encoding="utf-8")
    body = next(part.body for part in sections(markdown) if part.title == "Практика")
    [source] = [code for lang, code, _ in fenced_blocks(body) if lang == "python"]
    assert run_example(source, tmp_path) == "422 json_invalid 500\n"
