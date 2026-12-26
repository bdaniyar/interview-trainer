"""The public predictions remain runnable independently from HTTP Check submissions."""
from pathlib import Path

import pytest

from backend.app.content import content_repo
from runner.app.main import ExecutionRequest, execute_local
from tools.lesson_markdown import fenced_blocks, public_markdown, sections
from tools.tests.test_backend_check_contracts import failed_checks

ORDERS = "s12-api-pagination-filtering-sorting"
ACCESS = "s12-401-vs-403"
PROFILE = "s12-put-vs-patch"


@pytest.mark.parametrize(("slug", "expected"), [
    (PROFILE, ["False None", "True None", "True False"]),
    (ACCESS, ["401 Bearer", '403 Bearer error="insufficient_scope"']),
    (ORDERS, ["[1, 3]", "[4]"]),
])
def test_public_example_and_separate_check(slug, expected):
    path = Path(__file__).resolve().parents[2] / "content/stage-12" / slug
    parts = {s.title: s.body for s in sections((path / "lesson.md").read_text(encoding="utf-8"))}
    visible = public_markdown(parts["Примеры кода"])
    source, = [code for lang, code, _ in fenced_blocks(visible) if lang == "python"]
    assert source == (path / "example.py").read_text(encoding="utf-8")
    assert "\n".join(expected) not in visible
    example = execute_local(ExecutionRequest(
        mode="run", files={"example.py": source}, command=["python", "example.py"],
    ))
    assert example["exit_code"] == 0 and example["stdout"].splitlines() == expected
    assert failed_checks(slug, content_repo.starter_files(slug)["main.py"])
    assert not failed_checks(slug, content_repo.solution_files(slug)["main.py"])


@pytest.mark.parametrize(("slug", "line", "mistake", "case"), [
    (PROFILE, "if value is None:", "if not value:", "test_patch_preserves_absent_fields_and_false"),
    (PROFILE, "result.pop(key, None)", "result.pop(key)", "test_removal_can_repeat"),
    (ACCESS, "if scopes is None:", "if not scopes:", "test_empty_scopes_after_authentication"),
    (ACCESS, "if scopes is None:", "load()\n    if scopes is None:", "test_challenge_when_credentials_absent"),
    (ORDERS, "if key > boundary", "if key >= boundary", "test_filter_before_limit_and_stable_ties"),
    (ORDERS, "if len(keys) > limit:", "if len(keys) >= limit:", "test_empty_or_last_page"),
])
def test_http_contract_rejects_near_miss(slug, line, mistake, case):
    source = content_repo.solution_files(slug)["main.py"]
    assert source.count(line) == 1
    assert case in failed_checks(slug, source.replace(line, mistake))
