"""A public Run example is never an answer file or part of the graded starter."""
from pathlib import Path
import re
import subprocess
import sys
from xml.etree import ElementTree

import pytest

from backend.app.content import content_repo
from tools.lesson_markdown import disclosures, public_markdown


ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("path", sorted((ROOT / "content").glob("ai-stage-*/*/example.py")),
                         ids=lambda path: path.parent.name)
def test_prediction_is_runnable_and_result_is_hidden(path, tmp_path):
    slug = path.parent.name
    lesson = content_repo.lesson(slug)
    source = lesson["example_code"]
    assert source == path.read_text()
    assert source not in content_repo.solution_files(slug).values()
    assert path.name not in content_repo.starter_files(slug)
    answers = [item.body for item in disclosures(lesson["markdown"]) if "/lessons/" in item.body]
    answer, = answers
    url, = re.findall(r"\]\((/lessons/[-a-z0-9]+\.svg)\)", answer)
    assert url not in public_markdown(lesson["markdown"])
    svg = ElementTree.parse(ROOT / "frontend/public" / url.lstrip("/"))
    for tag in ("title", "desc"):
        assert svg.findtext("{http://www.w3.org/2000/svg}" + tag)
    expected, = re.findall(r"```text\n(.*?)```", answer, re.S)
    run = subprocess.run([sys.executable, "-I", str(path)], cwd=tmp_path, capture_output=True,
                         text=True, timeout=5, check=True)
    assert run.stdout == expected
    assert "Открыть пример" in public_markdown(lesson["markdown"])

