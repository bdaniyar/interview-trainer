"""Executable examples for curated early stages outside the Stage 8+ audit."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from tools.content_quality import lesson_issues
from tools.lesson_markdown import fenced_blocks, public_markdown, sections

CONTENT = Path(__file__).resolve().parents[2] / "content"


@pytest.mark.parametrize("lesson", [
    "stage-01/s01-truthiness",
    "stage-04/s04-iterable-vs-iterator",
    "functions-api/advanced-typing",
    "stage-06/s06-union-optional-and",
    "stage-06/s06-collection-and-callable-types",
    "functions-api/typeddict",
    "functions-api/protocol",
])
def test_examples_and_hidden_answers(lesson, tmp_path):
    bundle = CONTENT / lesson
    markdown = (bundle / "lesson.md").read_text()
    meta = json.loads((bundle / "metadata.json").read_text())
    questions = json.loads((bundle / "interview.json").read_text())
    assert lesson_issues(meta, markdown, questions) == []

    parts = {section.title: section.body for section in sections(markdown)}
    example = fenced_blocks(parts["Примеры кода"])
    assert [lang for lang, *_ in example] == ["python", "text"]
    if not meta["has_task"]:
        # Typing has Run and self-check. New learners should see the actual example.
        assert (bundle / "starter/main.py").read_text() == example[0][1]

    for label in ("Примеры кода", "Практика", "Предсказание результата кода", "Задача"):
        blocks = fenced_blocks(parts.get(label, ""))
        for i, (lang, source, _) in enumerate(blocks):
            if lang != "python":
                continue
            if label in {"Практика", "Задача"}:
                assert source not in public_markdown(parts[label])
            kind, expected, _ = blocks[i + 1]
            assert kind == "text"
            result = subprocess.run(
                [sys.executable, "-I", "-c", source],
                cwd=tmp_path, capture_output=True, text=True, timeout=10,
            )
            assert result.returncode == 0, result.stderr
            assert result.stdout == expected, label
