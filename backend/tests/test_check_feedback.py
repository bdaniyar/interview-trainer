"""Verify Backend Python Check at the API boundary without Docker or external services."""
import pytest
from sqlalchemy import select

from backend.app import main
from backend.app.database import SessionLocal
from backend.app.models import Attempt
from runner.app.main import ExecutionRequest, execute_local


def submission(source):
    return {"lesson_slug": "is-vs-eq", "files": {"main.py": source}}


def test_check_filters_pytest_output_before_display_and_persistence(client, monkeypatch):
    private = "hidden-input"
    tests = {"tests/test_main.py": """
import pytest
from main import answer

@pytest.mark.parametrize("value", ["hidden-input", "second-input"])
def test_normalize(value):
    assert answer(value) == "private-answer"
"""}

    async def runner(payload):
        assert "--tb=no" in payload["command"]
        result = execute_local(ExecutionRequest(**payload))
        assert private in result["stdout"]  # pytest includes the parameter even without a traceback
        return result

    monkeypatch.setattr(main.content_repo, "hidden_tests", lambda slug: tests)
    monkeypatch.setattr(main, "execute_in_runner", runner)
    response = client.post("/api/check", json=submission("def answer(value): return None"))
    response.raise_for_status()
    failed = response.json()
    assert not failed["passed"] and failed["xp_awarded"] == 0
    assert (failed["tests_passed"], failed["tests_total"]) == (0, 2)
    names = [case["name"] for case in failed["tests"]]
    assert len(set(names)) == 2 and names[0] in failed["stdout"]
    assert "test_normalize" in failed["stdout"] and "Run" in failed["stdout"]
    assert failed["stderr"] == ""
    with SessionLocal() as db:
        attempt = db.scalar(select(Attempt).where(Attempt.kind == "check"))
        assert (attempt.stdout, attempt.stderr) == (failed["stdout"], "")
    for marker in (private, "second-input", "private-answer", "assert ", "test_main.py", "Traceback"):
        assert marker not in response.text


def test_untrusted_output_never_reappears_as_case_name_or_message(client, monkeypatch):
    async def runner(payload):
        return {
            "stdout": "assert SECRET == 7", "stderr": "Traceback SECRET", "exit_code": 1,
            "duration_ms": 10, "timed_out": False, "tests_passed": 1, "tests_total": 2,
            "tests": [
                {"name": "test_same_object", "status": "passed", "passed": True},
                {"name": "test_SECRET", "status": "failed", "passed": False, "detail": "SECRET"},
            ],
        }

    monkeypatch.setattr(main, "execute_in_runner", runner)
    response = client.post("/api/check", json=submission("pass"))
    assert "SECRET" not in response.text
    assert response.json()["tests"] == [
        {"name": "test_same_object", "status": "passed", "passed": True},
        {"name": "Сценарий 2", "status": "failed", "passed": False},
    ]


@pytest.mark.parametrize(("source", "hint"), [
    ("def compare_objects(a, b): raise NotImplementedError('SECRET')", "незавершённая часть"),
    ("def broken(:", "Тесты не запустились"),
])
def test_check_hints_leave_detailed_debugging_to_run(client, monkeypatch, source, hint):
    async def runner(payload):
        return execute_local(ExecutionRequest(**payload))

    monkeypatch.setattr(main, "execute_in_runner", runner)
    response = client.post("/api/check", json=submission(source))
    assert hint in response.json()["stdout"] and "SECRET" not in response.text
    assert not response.json()["passed"]
    run = client.post("/api/run", json=submission("print('visible')\nraise ValueError('diagnostic')")).json()
    assert run["stdout"] == "visible\n" and "ValueError: diagnostic" in run["stderr"]


def test_timeout_never_echoes_partial_execution(client, monkeypatch):
    async def runner(payload):
        return {
            "stdout": "SECRET", "stderr": "SECRET", "exit_code": 124,
            "duration_ms": 4000, "timed_out": True, "tests_passed": 0, "tests_total": 0, "tests": [],
        }

    monkeypatch.setattr(main, "execute_in_runner", runner)
    response = client.post("/api/check", json=submission("pass"))
    assert "SECRET" not in response.text and "лимит времени" in response.json()["stdout"]
    assert response.json()["timed_out"] and not response.json()["passed"]


def test_backend_skipped_legacy_contract_still_allows_current_solution(client, monkeypatch):
    async def runner(payload):
        return execute_local(ExecutionRequest(**payload))

    monkeypatch.setattr(main, "execute_in_runner", runner)
    slug = "s08-sync-concurrency-and-parallelism"
    payload = {"lesson_slug": slug, "files": main.content_repo.solution_files(slug)}
    response = client.post("/api/check", json=payload)
    response.raise_for_status()
    result = response.json()
    assert result["passed"] and result["xp_awarded"] == 20
    assert any(case["status"] == "skipped" for case in result["tests"])
    assert "test_saved_v1_contract" in {case["name"] for case in result["tests"]}
    assert "pytest" not in result["stdout"] and "test_model[" not in response.text
    assert client.post("/api/check", json=payload).json()["xp_awarded"] == 0
