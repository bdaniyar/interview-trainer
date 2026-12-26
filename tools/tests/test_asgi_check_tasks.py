"""Check isolated lesson examples, submitted tests and realistic contract errors."""
import pytest

from backend.app.content import content_repo
from runner.app.main import ExecutionRequest, execute_local
from tools.lesson_markdown import disclosures, fenced_blocks, public_markdown, sections


def run(source):
    result = execute_local(ExecutionRequest(
        mode="run", files={"main.py": source}, command=["python", "main.py"],
    ))
    assert result["exit_code"] == 0, result
    return result["stdout"].strip()


def failures(slug, source):
    result = execute_local(ExecutionRequest(
        mode="check", files={"main.py": source}, tests=content_repo.hidden_tests(slug),
        command=["pytest", "-v", "--tb=short", "-p", "no:cacheprovider", "tests"],
    ))
    assert result["tests_total"] > 0, result
    failed = {case["name"] for case in result["tests"] if case["status"] == "failed"}
    assert result["exit_code"] == (1 if failed else 0), result
    return failed


@pytest.mark.parametrize(("slug", "demo"), [
    ("s14-lifespan", "{'pool': 'demo'}\n{'pool': 'demo'}\n['open', 'close']"),
    ("s15-serialization-and-model-dump",
     "{}\n{'guestName': None, 'notify': False}\n{'arrivalOn': '2026-07-03'}"),
    ("s18-fastapi-tests", "Проверка завершилась без ошибок"),
])
def test_open_example_and_separate_graded_task(slug, demo):
    _, directory = content_repo.lesson_dir(slug)
    lesson = content_repo.lesson(slug)
    parts = {section.title: section.body for section in sections(lesson["markdown"])}
    example = (directory / "example.py").read_text()
    [(lang, code, _)] = fenced_blocks(public_markdown(parts["Примеры кода"]))
    assert lang == "python" and code == example
    [answer] = disclosures(parts["Примеры кода"])
    [(fmt, expected, _)] = fenced_blocks(answer.body)
    assert fmt == "text" and run(example) == expected.strip()
    hints = disclosures(parts["Задача"])
    assert len(hints) == 2 and all(h.closed and not h.initially_open for h in hints)

    starter = content_repo.starter_files(slug)["main.py"]
    assert "Допиши" in run(starter)
    assert failures(slug, starter)
    guard = 'if __name__ == "__main__":'
    reference = content_repo.solution_files(slug)["main.py"]
    solved = reference + "\n" + guard + starter.split(guard, 1)[1]
    assert run(solved) == demo
    assert not failures(slug, solved)


@pytest.mark.parametrize(("slug", "before", "after", "expected"), [
    ("s14-lifespan", "try:\n            yield\n        finally:\n            await pool.aclose()",
     "yield\n        await pool.aclose()", "test_exit_after_exception_in_lifespan"),
    ("s15-serialization-and-model-dump", "exclude_unset=True", "exclude_defaults=True",
     "test_omitted_and_explicit_defaults"),
    ("s15-serialization-and-model-dump", 'include={"guest_name", "arrival_on", "notify"},',
     'exclude={"internal_note"},', "test_public_fields_only"),
    ("s18-fastapi-tests", "assert calls == [7]\n    finally:", "\n    finally:",
     "test_detect_write_on_rejection"),
    ("s18-fastapi-tests", "overrides[writer] = previous", "overrides.pop(writer)",
     "test_correct_route_and_restore_override"),
])
def test_defect_is_rejected(slug, before, after, expected):
    reference = content_repo.solution_files(slug)["main.py"]
    assert reference.count(before) == 1
    assert expected in failures(slug, reference.replace(before, after))
