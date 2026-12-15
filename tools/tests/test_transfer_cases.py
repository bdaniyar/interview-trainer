"""Each follow-up must run below the unmodified example, including its asserts."""

from pathlib import Path
import subprocess
import sys

import pytest

from tools.lesson_markdown import disclosures, fenced_blocks, public_markdown, sections


CONTENT = Path(__file__).resolve().parents[2] / "content"


def exercise(slug):
    folder = CONTENT / f"stage-{slug[1:3]}" / slug
    markdown = (folder / "lesson.md").read_text(encoding="utf-8")
    parts = {s.title: s.body for s in sections(markdown)}
    starter = (folder / "starter/main.py").read_text(encoding="utf-8")
    assert fenced_blocks(parts["Примеры кода"])[0][1] == starter
    task = parts["Задача"]
    hint, explanation = disclosures(task)
    assert all(d.closed and not d.initially_open for d in (hint, explanation))
    language, follow_up, _ = fenced_blocks(explanation.body)[0]
    assert language == "python"
    assert follow_up not in public_markdown(task) and follow_up not in hint.body
    return starter, follow_up


def run(tmp_path, source):
    result = subprocess.run(
        [sys.executable, "-I", "-c", source], cwd=tmp_path, timeout=5,
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.splitlines()


@pytest.mark.parametrize(("slug", "expected"), [
    ("s25-logs-vs-metrics-vs-traces", ["4 3 6"]),
    ("s25-backend-signals", ["0.1 ошибок/с, 10%", "0.2 ошибок/с, 2%"]),
    ("s28-big-o", ["[True, True, True] 3", "[False, False, False] 12"]),
    ("s28-array-list", ["archived new"]),
    ("s28-hash-table-dict-set", ["-2 -2 [-1, -2]"]),
    ("s28-stack", ["[None, 0, 2, 0]"]),
    ("s28-queue-deque", [
        "{'A': 0, 'B': 1, 'D': 1, 'E': 2}",
        "{'A': 0, 'B': 1, 'D': 2, 'E': 3}",
    ]),
    ("s28-binary-search", ["0 0", "1 1", "3 None", "4 None"]),
    ("s28-sorting-basics", [
        "['A', 'B', 'C', 'D']", "['C', 'A', 'B', 'D']", "['C', 'B', 'A', 'D']",
    ]),
    ("s28-backend-oriented-coding-set", [
        "[('busy', 1), ('denied', 1)]", "[('timeout', 1), ('busy', 1)]",
    ]),
    ("s29-cache-placement", ["1 10"]),
])
def test_disclosed_follow_up_preserves_starter_output(slug, expected, tmp_path):
    starter, follow_up = exercise(slug)
    baseline = run(tmp_path, starter)
    assert run(tmp_path, starter + "\n" + follow_up) == baseline + expected


@pytest.mark.parametrize(("slug", "before", "after", "expected"), [
    ("s25-logs-vs-metrics-vs-traces", '"/payments/{id}"', '"/bookings/{id}"', "5 2 6"),
    ("s25-backend-signals", "(1860, 43)", "(1260, 31)", "0.0 ошибок/с, нет запросов"),
    ("s28-backend-oriented-coding-set", '["timeout", "busy", "denied"]',
     '["timeout", "busy", "denied", "denied"]', "[('denied', 2), ('timeout', 1)]"),
    ("s29-cache-placement", "range(10)", "range(11)", "2 11"),
])
def test_changed_input_recomputes_result(slug, before, after, expected, tmp_path):
    starter, follow_up = exercise(slug)
    assert follow_up.count(before) == 1
    assert run(tmp_path, starter + "\n" + follow_up.replace(before, after))[-1] == expected


def test_jwt_instruction_removes_a_complete_entry():
    path = CONTENT / "stage-13/s13-jwt-pitfalls/lesson.md"
    parts = {s.title: s.body for s in sections(path.read_text(encoding="utf-8"))}
    source = fenced_blocks(public_markdown(parts["Практика"]))[0][1]
    fragment = '"sub": "student-7",'
    assert f"`{fragment}`" in public_markdown(parts["Задача"])
    assert source.count(fragment) == 1
    changed = source.split("cases =", 1)[0].replace(fragment, "") + "print(count_reads(issue()))"
    compile(changed, str(path), "exec")


def test_tie_prediction_precedes_the_expected_order(tmp_path):
    slug = "s28-backend-oriented-coding-set"
    starter, _ = exercise(slug)
    lesson = (CONTENT / "stage-28" / slug / "lesson.md").read_text(encoding="utf-8")
    first = lesson.split("## Типичные ошибки")[0]
    expected = "[('busy', 2), ('timeout', 2)]"
    assert run(tmp_path, starter) == [expected]
    prompt = public_markdown(first)
    assert expected not in prompt and expected.replace("'", '"') not in prompt
    assert "порядок определяет имя" not in prompt and "(-count, name)" not in prompt
    answer = disclosures(first)[-1]
    assert answer.closed and not answer.initially_open and expected in answer.body
