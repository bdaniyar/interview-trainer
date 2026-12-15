"""Execute Stage 13's in-editor examples with their optional, closed self-checks."""
from pathlib import Path

import pytest

from runner.app.main import ExecutionRequest, execute_local
from tools.lesson_markdown import disclosures, fenced_blocks, public_markdown, sections

LESSONS = Path(__file__).resolve().parents[2] / "content/stage-13"


# 13.4 and 13.6 need a separate PyJWT environment, outside the Python Runner.
@pytest.mark.parametrize(("slug", "expected"), [
    ("access-and-refresh-tokens", ["True False"]),
    ("oauth2-basics", ["[True, False, False]"]),
    ("authorization-code-plus-pkce", ["['B']"]),
    ("sql-injection", ["[(1,), (2,)]", "[(2,), (1,)]"]),
    ("xss", ["['a'] 3 < 5", "[] 3 < 5"]),
    ("secret-management", ["NOTES_API_KEY is required"] * 2),
    ("rate-limiting", [
        "report 10 202 None 1", "report 20 202 None 2", "report 59 429 1 2",
        "summary 59 202 None 3", "report 60 202 None 4",
    ]),
    ("input-validation-and-file-upload-security", ["published 1", "size limit 1", "schema 1"]),
])
def test_synthetic_example_and_closed_practice(slug, expected):
    markdown = (LESSONS / f"s13-{slug}/lesson.md").read_text(encoding="utf-8")
    parts = {section.title: section.body for section in sections(markdown)}
    practice = parts["Практика"]
    hint, answer = disclosures(practice)
    assert not hint.initially_open and not answer.initially_open
    example = fenced_blocks(parts["Примеры кода"])[0][1]
    assert (LESSONS / f"s13-{slug}/starter/main.py").read_text(encoding="utf-8") == example
    extra = fenced_blocks(answer.body)[0][1]
    assert extra not in public_markdown(practice)
    result = execute_local(ExecutionRequest(
        mode="run",
        files={"main.py": example + "\n" + extra},
        command=["python", "main.py"],
    ))
    assert result["exit_code"] == 0, result["stderr"]
    # The walkthrough prints one line, then the appended exercise records its observations.
    assert result["stdout"].splitlines()[1:] == expected
