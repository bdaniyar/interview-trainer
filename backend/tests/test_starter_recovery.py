"""A newly graded lesson must not replace files left by an earlier visit."""
import json

import pytest

from backend.app import main as main_module
from backend.app.content import ContentRepository


SLUG = "test-recovery"
PATH = f"/api/lessons/{SLUG}"
STARTER = "def export(data):\n    raise NotImplementedError\n"
EXAMPLE = "print('пример')\n"
DRAFT = {"main.py": "# моя старая заметка\n", "draft.py": "print(42)\n", "lib.py": "VALUE = 3\n"}


@pytest.fixture
def bundle(tmp_path, monkeypatch):
    directory = tmp_path / "module" / SLUG
    (directory / "starter").mkdir(parents=True)
    (directory / "starter/main.py").write_text(STARTER, encoding="utf-8")
    (directory / "example.py").write_text(EXAMPLE, encoding="utf-8")
    (directory / "lesson.md").write_text("# Test", encoding="utf-8")
    for name in ("solution", "tests"):
        (directory / name).mkdir()
        (directory / name / "private.py").write_text("private-marker", encoding="utf-8")
    (directory / "metadata.json").write_text(json.dumps({
        "slug": SLUG, "order": 1, "module_slug": "module", "has_task": True,
        "content_status": "complete", "tracks": ["full"],
    }), encoding="utf-8")
    monkeypatch.setattr(main_module, "content_repo", ContentRepository(tmp_path))
    return directory


def test_separate_starter_only_for_a_changed_saved_main(client, bundle):
    initial = client.get(PATH).json()
    assert initial["files"] == {"main.py": STARTER}
    assert initial["example_code"] == EXAMPLE
    assert "starter_code" not in initial

    client.put(PATH + "/files", json={"files": DRAFT}).raise_for_status()
    for _ in range(2):
        response = client.get(PATH)
        assert "private-marker" not in response.text
        lesson = response.json()
        assert lesson["starter_code"] == STARTER
        assert lesson["example_code"] == EXAMPLE
        assert lesson["files"] == DRAFT
        assert lesson["progress"] == initial["progress"]

    restored = {**DRAFT, "main.py": STARTER, "draft_2.py": DRAFT["main.py"]}
    client.put(PATH + "/files", json={"files": restored}).raise_for_status()
    lesson = client.get(PATH).json()
    assert "starter_code" not in lesson
    assert lesson["files"] == restored
    assert lesson["example_code"] == EXAMPLE


@pytest.mark.parametrize("case", ["multi", "no-demo", "ungraded", "ai", "postgres"])
def test_starter_recovery_scope(client, bundle, case):
    metadata_path = bundle / "metadata.json"
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    if case == "multi":
        (bundle / "starter/lib.py").write_text("print(3)", encoding="utf-8")
    elif case == "no-demo":
        (bundle / "example.py").rename(bundle / "different.py")
    elif case == "ungraded":
        metadata["has_task"] = False
    elif case == "ai":
        metadata["tracks"] = ["ai-engineering"]
    elif case == "postgres":
        metadata["module_slug"] = "stage-11"
    metadata_path.write_text(json.dumps(metadata), encoding="utf-8")

    client.put(PATH + "/files", json={"files": DRAFT}).raise_for_status()
    lesson = client.get(PATH).json()
    assert lesson["files"] == DRAFT
    assert "starter_code" not in lesson
    if case != "no-demo":
        assert lesson["example_code"] == EXAMPLE
