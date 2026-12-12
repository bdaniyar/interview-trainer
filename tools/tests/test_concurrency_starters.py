"""Run the ungraded Stage 9 editor files in fresh interpreters, including spawn."""
import json
from pathlib import Path
import re
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[2] / "content" / "concurrency"


def run_file(folder, source):
    script = folder / "main.py"
    script.write_text(source, encoding="utf-8")
    return subprocess.run(
        [sys.executable, "main.py"], cwd=folder, capture_output=True, text=True, timeout=4
    )


@pytest.mark.parametrize(
    "slug, original, new_input, output",
    [
        ("threads", "args=(2,)", "args=(3,)", "400\n"),
        ("processes", "[2, 3, 4]", "[0, -2]", "[0, 4]\n[]\n"),
        ("processes", "[2, 3, 4]", "[]", "[]\n[]\n"),
        ("thread-pool", '("report", "avatar")', '("avatar", "report")', "[120, 450]\n"),
    ],
)
def test_editor_matches_lesson_and_recomputes_on_input(tmp_path, slug, original, new_input, output):
    bundle = ROOT / slug
    assert json.loads((bundle / "metadata.json").read_text())["has_task"] is False
    source = (bundle / "starter/main.py").read_text()
    # test_content_curation already checks stdout of each original lesson demo.
    example = re.search(r"```python\n(.*?)```", (bundle / "lesson.md").read_text(), re.S)
    assert example and source == example.group(1)
    assert source.count(original) == 1
    result = run_file(tmp_path, source.replace(original, new_input))
    assert result.returncode == 0, result.stderr
    assert result.stdout == output


def test_worker_error_reaches_result_before_print(tmp_path):
    source = (ROOT / "thread-pool/starter/main.py").read_text()
    result = run_file(tmp_path, source.replace('("report", "avatar")', '("report", "missing")'))
    assert result.returncode != 0
    assert "KeyError: 'missing'" in result.stderr
    assert "future.result()" in result.stderr
    assert not result.stdout
