from __future__ import annotations

import json
from pathlib import Path

import pytest

from backend.app.content import ContentRepository
from backend.app import main as main_module


def test_course_catalog_contains_complete_backend_curriculum(client):
    response = client.get("/api/course")
    assert response.status_code == 200
    payload = response.json()
    catalog = json.loads((Path(__file__).parents[2] / "content/curriculum.json").read_text())
    expected = {item["id"]: item["implementation_slug"] for stage in catalog["stages"]
                for item in stage["lessons"] if item["content_status"] == "complete"}
    assert payload["summary"]["total"] == len(expected)
    assert {item["id"]: item["slug"] for module in payload["modules"] for item in module["lessons"]} == expected
    assert len(payload["modules"]) >= 30
    assert payload["modules"][0]["lessons"][0]["slug"] == "s00-diagnosticheskii-junior-python-backend-interview"


def test_full_interview_and_thematic_sets(client):
    full = client.get("/api/interview").json()
    assert full["active_set"] == "full-junior-backend"
    assert len(full["questions"]) == 25
    assert len(full["sets"]) == 20
    sql = client.get("/api/interview", params={"set_slug": "sql"}).json()
    assert len(sql["questions"]) == 30
    assert all(question["stage_slug"] == "stage-10" for question in sql["questions"])


def test_lesson_exposes_learn_flow_and_answer_levels(client):
    payload = client.get("/api/lessons/s02-dict").json()
    markdown = payload["markdown"]
    headings = [
        "## Теория",
        "### Что это",
        "### Как работает",
        "### Пример",
        "## Что нужно знать на Junior",
        "## Типичные ошибки",
        "## Практика",
        "## Вопросы с собеседований",
        "## Хорошие ответы",
        "## Критерии хорошего ответа",
    ]
    positions = [markdown.index(heading) for heading in headings]
    assert positions == sorted(positions)
    question = payload["interview"][0]
    assert question["short_answer"]
    assert question["junior_answer"]
    assert question["follow_up_question"]
    assert question["follow_up_answer"]


def test_workspace_ignores_generated_bytecode(client, monkeypatch, tmp_path):
    lesson = tmp_path / "module" / "test-workspace"
    lesson.mkdir(parents=True)
    (lesson / "metadata.json").write_text(
        json.dumps({"slug": "test-workspace", "order": 1, "module_slug": "module"}), encoding="utf-8"
    )
    (lesson / "lesson.md").write_text("# Test", encoding="utf-8")
    for folder in ("starter", "solution"):
        directory = lesson / folder
        (directory / "__pycache__").mkdir(parents=True)
        (directory / "__pycache__" / "main.cpython-312.pyc").write_bytes(b"\xff\x00")
        (directory / "old.pyc").write_bytes(b"\xff\x00")
        (directory / "nested").mkdir()
        (directory / "main.py").write_text("print('example')\n", encoding="utf-8")
        (directory / "nested" / "data.txt").write_text("example", encoding="utf-8")

    repository = ContentRepository(tmp_path)
    monkeypatch.setattr(main_module, "content_repo", repository)
    expected = {"main.py": "print('example')\n", "nested/data.txt": "example"}
    response = client.get("/api/lessons/test-workspace")
    assert response.status_code == 200
    assert response.json()["files"] == expected
    assert repository.solution_files("test-workspace") == expected


def test_user_files_survive_lesson_reload(client):
    files = {"main.py": "print('saved')\n", "service.py": "VALUE = 42\n"}
    saved = client.put("/api/lessons/is-vs-eq/files", json={"files": files})
    assert saved.status_code == 200
    lesson = client.get("/api/lessons/is-vs-eq").json()
    assert lesson["files"] == files
    assert "example_code" not in lesson  # graded lesson


def test_saved_draft_keeps_current_backend_example_available(client):
    path = "/api/lessons/pytest"
    fresh = client.get(path).json()
    assert "example_code" not in fresh
    assert "pytest.main" in fresh["files"]["main.py"]
    client.put(path + "/files", json={"files": fresh["files"]}).raise_for_status()
    assert "example_code" not in client.get(path).json()

    draft = {"main.py": "# старая заготовка\n", "notes.py": "# мой конспект\n"}
    client.put(path + "/files", json={"files": draft}).raise_for_status()
    restored = client.get(path).json()
    assert restored["files"] == draft
    assert restored["example_code"] == fresh["files"]["main.py"]
    assert restored["progress"] == fresh["progress"]
    assert client.get(path).json()["files"] == draft


@pytest.mark.parametrize("slug", ["ai01-ai-roles-and-boundaries", "s10-select-aliases-and-expressions"])
def test_saved_files_do_not_enable_python_examples_in_other_workspaces(client, slug):
    path = f"/api/lessons/{slug}"
    draft = {"main.py": "# draft"}
    client.put(path + "/files", json={"files": draft}).raise_for_status()
    lesson = client.get(path).json()
    assert lesson["files"] == draft
    assert "example_code" not in lesson


def test_open_lesson_marks_it_in_progress(client):
    response = client.post("/api/lessons/generators/open")
    assert response.json()["status"] == "in_progress"
    course = client.get("/api/course").json()
    generators = next(item for module in course["modules"] for item in module["lessons"] if item["slug"] == "generators")
    assert generators["status"] == "in_progress"


def test_successful_check_awards_xp_only_once(client, monkeypatch):
    async def fake_runner(_payload):
        return {
            "stdout": "3 passed\n",
            "stderr": "",
            "exit_code": 0,
            "timed_out": False,
            "duration_ms": 20,
            "tests": [
                {"name": "test_same_object", "status": "passed", "passed": True},
                {"name": "test_equal_distinct_objects", "status": "passed", "passed": True},
                {"name": "test_different_values", "status": "passed", "passed": True},
            ],
            "tests_passed": 3,
            "tests_total": 3,
        }

    monkeypatch.setattr(main_module, "execute_in_runner", fake_runner)
    payload = {"lesson_slug": "is-vs-eq", "files": {"main.py": "pass\n"}, "entrypoint": "main.py"}
    first = client.post("/api/check", json=payload).json()
    second = client.post("/api/check", json=payload).json()
    assert first["passed"] is True and first["xp_awarded"] == 20 and first["xp"] == 20
    assert second["passed"] is True and second["xp_awarded"] == 0 and second["xp"] == 20
    course = client.get("/api/course").json()
    assert course["summary"]["completed"] == 1


def test_theory_completion_is_idempotent(client):
    first = client.post("/api/progress/generators/theory", json={"completed": True}).json()
    second = client.post("/api/progress/generators/theory", json={"completed": True}).json()
    assert first["xp_awarded"] == 5
    assert second["xp_awarded"] == 0
    assert second["xp"] == 5


def test_ai_catalog_and_guided_completion_preserve_backend_progress(client):
    slug = "ai01-ai-roles-and-boundaries"
    backend_slug = "generators"
    files = {"main.py": "print('backend draft')", "notes.py": "X = 4"}
    client.put(f"/api/lessons/{backend_slug}/files", json={"files": files}).raise_for_status()
    client.post(f"/api/lessons/{backend_slug}/open").raise_for_status()
    client.post(f"/api/progress/{backend_slug}/theory", json={}).raise_for_status()
    baseline = client.get("/api/course").json()
    assert baseline["ai"]["summary"]["completed"] == 0
    assert baseline["ai"]["summary"]["total"] == sum(len(module["lessons"]) for module in baseline["ai"]["modules"])
    assert sum(stage["planned"] for stage in baseline["ai"]["roadmap"]) + baseline["ai"]["summary"]["total"] == 72
    assert slug not in {item["slug"] for module in baseline["modules"] for item in module["lessons"]}
    lesson = client.get(f"/api/lessons/{slug}").json()
    assert lesson["workspace_kind"] == "python"
    assert set(lesson["files"]) == {"main.py", "public_cases.py"}
    assert not lesson["has_task"] and lesson["has_solution"]
    assert "tests" not in lesson and "hidden_tests" not in lesson
    assert client.get("/api/lessons/ai05-tool-calling-loop").status_code == 404
    assert client.post(f"/api/check", json={"lesson_slug": slug, "files": lesson["files"]}).status_code == 409
    client.post(f"/api/lessons/{slug}/open").raise_for_status()
    assert client.post(f"/api/progress/{slug}/theory", json={}).json()["xp_awarded"] == 5
    assert client.post(f"/api/progress/{slug}/theory", json={}).json()["xp_awarded"] == 0
    after = client.get("/api/course").json()
    assert after["summary"] == {**baseline["summary"], "xp": baseline["summary"]["xp"] + 5}
    assert after["summary"]["last_opened_lesson"] == backend_slug
    assert after["modules"] == baseline["modules"]
    assert after["ai"]["summary"]["completed"] == 1
    assert after["ai"]["summary"]["percent"] == round(100 / after["ai"]["summary"]["total"])
    assert client.get(f"/api/lessons/{backend_slug}").json()["files"] == files


def test_ai_check_feedback_hides_cases_and_completes_only_requested_lesson(client, monkeypatch):
    slug = "ai03-direct-provider-adapter"
    private = "private test source and fixture values"
    skipped = True

    async def runner(payload):
        assert "--tb=no" in payload["command"] and "tests/test_main.py" in payload["tests"]
        return {
            "stdout": private, "stderr": private, "exit_code": 0, "duration_ms": 10, "timed_out": False,
            "tests_total": 2, "tests_passed": 1 if skipped else 2,
            "tests": [
                {"name": "case_a[private]", "status": "passed", "passed": True},
                {"name": "case_b[private]", "status": "skipped" if skipped else "passed", "passed": not skipped},
            ],
        }

    monkeypatch.setattr(main_module, "execute_in_runner", runner)
    payload = {"lesson_slug": slug, "files": {"main.py": "print('saved')"}}
    rejected = client.post("/api/check", json=payload).json()
    assert not rejected["passed"] and rejected["xp_awarded"] == 0
    assert "private" not in str(rejected)
    skipped = False
    accepted = client.post("/api/check", json=payload).json()
    assert accepted["passed"] and accepted["xp_awarded"] == 20
    assert client.post("/api/check", json=payload).json()["xp_awarded"] == 0
    assert client.get(f"/api/lessons/{slug}").json()["progress"]["task_completed"]
    assert not client.get("/api/lessons/ai03-messages-and-instructions").json()["progress"]["task_completed"]
    course = client.get("/api/course").json()
    assert course["ai"]["summary"]["completed"] == 1 and course["summary"]["completed"] == 0


def frozen_ai_repository(destination, current, release):
    root = Path(__file__).resolve().parents[2]
    manifest = (root / f"tools/tests/fixtures/ai-{release}-manifest.json").read_text()
    old_slugs = {item["slug"] for stage in json.loads(manifest)["stages"] for item in stage["lessons"]}
    destination.mkdir()
    (destination / "ai_curriculum.json").write_text(manifest)
    (destination / "interview_sets.json").symlink_to(current.root / "interview_sets.json")
    for source in current.root.glob("*/*/metadata.json"):
        lesson = source.parent
        if lesson.parent.name.startswith("ai-stage-") and lesson.name not in old_slugs:
            continue
        link = destination / lesson.relative_to(current.root)
        link.parent.mkdir(exist_ok=True)
        link.symlink_to(lesson, target_is_directory=True)
    return ContentRepository(destination)


@pytest.mark.parametrize(
    ("release", "successor", "old_total", "new_total"),
    [
        ("r0", "r1", 15, 29),
        ("r1", "r2", 29, 36),
        ("r2", "r3", 36, 46),
        ("r3", "r4", 46, 58),
        ("r4", "r5-replay", 58, 62),
        ("r5-replay", None, 62, None),
    ],
)
def test_expansion_preserves_synthetic_progress_and_files(
    client, monkeypatch, tmp_path, release, successor, old_total, new_total
):
    current = main_module.content_repo
    previous = frozen_ai_repository(tmp_path / "previous", current, release)
    next_catalog = frozen_ai_repository(tmp_path / "next", current, successor) if successor else current
    previous_ai_slugs = {lesson["slug"] for module in previous.modules(track="ai-engineering") for lesson in module["lessons"]}
    if new_total is None:
        manifest = json.loads((current.root / "ai_curriculum.json").read_text())
        new_total = manifest["release_lesson_count"]
        assert new_total > old_total
    monkeypatch.setattr(main_module, "content_repo", previous)
    ai_slug = "ai01-ai-roles-and-boundaries"
    backend_slug = "generators"
    saved_slugs = [ai_slug, backend_slug]
    latest_lessons = {"r4": "ai08-multi-tool-agent-project", "r5-replay": "ai09-replay-idempotency"}
    if release in latest_lessons:
        latest_slug = latest_lessons[release]
        saved_slugs.append(latest_slug)
        client.post(f"/api/lessons/{latest_slug}/open").raise_for_status()
        client.put(f"/api/lessons/{latest_slug}/files", json={"files": {"main.py": "# existing draft"}}).raise_for_status()
    for slug in (ai_slug, backend_slug):
        client.post(f"/api/lessons/{slug}/open").raise_for_status()
        client.put(f"/api/lessons/{slug}/files", json={"files": {"main.py": f"# saved {slug}"}}).raise_for_status()
        client.post(f"/api/progress/{slug}/theory", json={}).raise_for_status()
    question = client.get("/api/interview").json()["questions"][0]
    answer = {"question_id": question["id"], "answer": "Synthetic interview answer"}
    assert client.post("/api/interview/complete", json=answer).json()["xp_awarded"] == 5
    assert client.put("/api/preferences", json={"theme": "light"}).json()["theme"] == "light"
    interview = client.get("/api/interview").json()
    assert interview["questions"][0]["completed"]
    before = client.get("/api/course").json()
    stored = {slug: client.get(f"/api/lessons/{slug}").json() for slug in saved_slugs}
    assert before["ai"]["summary"] == {"total": old_total, "completed": 1, "percent": round(100 / old_total)}

    monkeypatch.setattr(main_module, "content_repo", next_catalog)
    after = client.get("/api/course").json()
    assert after["ai"]["summary"] == {"total": new_total, "completed": 1, "percent": round(100 / new_total)}
    assert after["summary"] == before["summary"]
    assert client.get("/api/interview").json() == interview
    assert client.post("/api/interview/complete", json=answer).json()["xp_awarded"] == 0
    for slug, lesson in stored.items():
        observed = client.get(f"/api/lessons/{slug}").json()
        assert (observed["progress"], observed["files"]) == (lesson["progress"], lesson["files"])
    if release == "r4":
        ai9 = after["ai"]["modules"][-1]
        assert ai9["slug"] == "ai-stage-09"
        assert [lesson["slug"] for lesson in ai9["lessons"]] == [
            "ai09-langgraph-state-model", "ai09-checkpoint-persistence",
            "ai09-interrupt-and-resume", "ai09-replay-idempotency",
        ]
        assert all(lesson["practice"] == "graded" and lesson["has_task"] for lesson in ai9["lessons"])
        assert [stage["planned"] for stage in after["ai"]["roadmap"]] == [0] * 8 + [3, 7]
        assert client.get("/api/lessons/ai09-agent-regression-evals").status_code == 404
        assert client.get("/api/lessons/ai10-production-ai-contracts").status_code == 404
    published_slugs = {lesson["slug"] for module in after["ai"]["modules"] for lesson in module["lessons"]}
    assert previous_ai_slugs < published_slugs
    for slug in published_slugs - previous_ai_slugs:
        progress = client.get(f"/api/lessons/{slug}").json()["progress"]
        assert not progress["task_completed"] and not progress["theory_completed"]


@pytest.mark.parametrize("slug", ["ai02-context-window-budget", "ai05-tool-call-protocol"])
def test_public_prediction_is_available_without_overwriting_drafts(client, slug):
    url = "/api/lessons/" + slug
    initial = client.get(url).json()
    assert initial["example_code"] and "example.py" not in initial["files"]
    draft = {"main.py": "# learner work", "example.py": "# existing file"}
    client.put(url + "/files", json={"files": draft}).raise_for_status()
    after = client.get(url).json()
    assert after["example_code"] == initial["example_code"]
    assert after["files"] == draft
    assert after["progress"] == initial["progress"]
