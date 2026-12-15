"""A project walkthrough still opens a Python editor and autosaves its files."""
import pytest


@pytest.mark.parametrize("slug", [
    "s20-broker-fundamentals",
    "s20-rabbitmq-basics",
    "s20-kafka-basics",
    "s27-microservices",
    "s27-repository-pattern",
    "s27-adapter",
])
def test_ungraded_lesson_can_autosave_on_first_open_and_retain_old_notes(client, slug):
    path = f"/api/lessons/{slug}"
    lesson = client.get(path).json()
    assert lesson["workspace_kind"] == "python" and lesson["has_task"] is False
    files = lesson["files"]
    # This is what CodeWorkspace sends even before the first edit.
    response = client.put(path + "/files", json={"files": files})
    assert response.status_code == 200, (slug, list(files), response.status_code)
    assert files["main.py"].strip()
    draft = {"main.py": "print('earlier draft')\n", "notes.py": "# keep both\n"}
    assert client.put(path + "/files", json={"files": draft}).status_code == 200
    assert client.get(path).json()["files"] == draft
    assert not client.get(path).json()["progress"]["task_completed"]
