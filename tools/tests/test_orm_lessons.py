"""Exercise the published examples on disposable local databases."""
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
MIGRATIONS = ROOT / "scripts/booking_migrations"


def run(script):
    return subprocess.run(
        [sys.executable, str(script)], cwd=script.parent, capture_output=True,
        text=True, timeout=20,
    )


@pytest.mark.parametrize(("lesson", "expected"), [
    ("s16-relationships", "True None\n1 1\n[(207, 1)]"),
    ("s16-session-lifecycle", "0 422 []\n207 201 [207]\n207 409 [207]"),
    ("s16-add-flush-commit-and-refresh", "None\n1\n207\n208\n[]"),
    ("s16-rollback", "нужен rollback\n['a@example.com']"),
    ("s16-explicit-transactions", "[(1, 20), (2, 5)]"),
    ("s16-n-plus-1", "[2, 0] 3\n[2, 0] 2"),
    ("s17-autogenerate", "['add_column', 'remove_column']\nApril"),
    ("s17-data-migrations", "1\n0\n['arun', 'keep']"),
])
def test_lesson_output(tmp_path, lesson, expected):
    path = ROOT / "content" / f"stage-{lesson[1:3]}" / lesson / "lesson.md"
    source = path.read_text(encoding="utf-8").split("## Примеры кода", 1)[1]
    script = tmp_path / "example.py"
    script.write_text(re.search(r"```python\n(.*?)\n```", source, re.S).group(1), encoding="utf-8")
    result = run(script)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == expected


@pytest.mark.parametrize("split_commits", [False, True], ids=["solution", "two-commits"])
def test_transfer_check_requires_atomicity(tmp_path, split_commits):
    lesson = ROOT / "content/stage-16/s16-explicit-transactions"
    shutil.copytree(lesson / "tests", tmp_path / "tests")
    main = tmp_path / "main.py"
    if split_commits:
        main.write_text("""def transfer(session, source, target, amount):
    if amount <= 0 or amount > source.balance:
        raise ValueError
    source.balance -= amount
    session.commit()
    target.balance += amount
    session.commit()
""", encoding="utf-8")
    else:
        shutil.copyfile(lesson / "solution/main.py", main)

    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"],
        cwd=tmp_path, capture_output=True, text=True, timeout=20,
    )
    assert result.returncode == (1 if split_commits else 0), result.stdout + result.stderr
    if split_commits:
        assert "test_credit_failure_rolls_back_debit" in result.stdout
        assert "(17, 5)" in result.stdout


def test_revision_path_with_old_booking(tmp_path):
    lab = shutil.copytree(MIGRATIONS, tmp_path / "lab", ignore=shutil.ignore_patterns("__pycache__"))
    result = run(lab / "verify.py")
    assert result.returncode == 0, result.stderr
    before = "bookings ['id', 'room'] [(1, 207)]"
    added = "note ['id', 'room', 'note'] [(1, 207, None)]"
    edited = "note ['id', 'room', 'note'] [(1, 207, 'late')]"
    assert result.stdout.splitlines() == [before, added, edited, before, added]

    # A downgrade that only moves the version pointer must fail the exercise.
    revision = lab / "versions/002_note.py"
    source = revision.read_text(encoding="utf-8")
    revision.write_text(source.replace('op.drop_column("bookings", "note")', 'pass'), encoding="utf-8")
    result = run(lab / "verify.py")
    assert result.returncode != 0
    assert "Expected bookings" in result.stderr
