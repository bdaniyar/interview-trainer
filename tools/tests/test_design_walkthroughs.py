"""Executable self-checks. These lessons intentionally do not award Check XP."""
from pathlib import Path
import runpy
import sqlite3

import pytest

CONTENT = Path(__file__).resolve().parents[2] / "content"


def run_example(slug):
    directory = CONTENT / f"stage-{slug[1:3]}" / slug
    path = directory / "starter/main.py"
    example = (directory / "lesson.md").read_text(encoding="utf-8").split("```python\n")[1].split("```")[0]
    assert example == path.read_text(encoding="utf-8")
    return runpy.run_path(str(path))


def test_number_of_calls_changes_with_page_size(capsys):
    state = run_example("s29-database-bottlenecks")
    assert capsys.readouterr().out.splitlines() == [
        "[(10, 'Мира'), (11, 'Дан'), (12, 'Мира')]", "4 SELECT → 1 SELECT"
    ]
    assert state["first_count"] == 4
    db = sqlite3.connect(":memory:")
    try:
        db.executescript("""
            CREATE TABLE customer(id INTEGER PRIMARY KEY, name TEXT);
            CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INTEGER);
            INSERT INTO customer VALUES (1, 'Мира');
        """)
        db.executemany("INSERT INTO orders VALUES (?, 1)", [(i,) for i in range(10, 33)])
        rows, first, joined = state["compare"](db)
        assert (first, joined) == (24, 1)
        assert rows == [(i, "Мира") for i in range(10, 33)]
    finally:
        db.close()


def test_no_cursor_jump_after_reconnect(capsys):
    state = run_example("s29-chat-websocket-design")
    message, merge = state["Message"], state["merge_after"]
    assert capsys.readouterr().out.splitlines() == ["[11, 12, 13]", "[11]"]
    a, b, c = (message(i, str(i)) for i in (22, 23, 24))
    assert merge(21, [b], [c, b]) == []
    assert merge(21, [a, b], [c, b]) == [a, b, c]
    assert merge(24, [a, b], [c]) == []


def test_confirmation_cannot_publish_a_different_version(capsys):
    state = run_example("s29-file-upload-design")
    upload, finalize = state["Upload"](8, "stage/test", 64), state["finalize"]
    assert capsys.readouterr().out.splitlines() == ["v1", "conflict v1"]
    assert finalize(upload, 8, "stage/test", 0, "v3") == "invalid"
    assert finalize(upload, 8, "stage/other", 64, "v3") == "denied"
    assert upload.ready_version is None
    assert finalize(upload, 8, "stage/test", 64, "v3") == "ready"
    assert finalize(upload, 7, "stage/test", 64, "v3") == "denied"
    assert finalize(upload, 8, "stage/test", 64, "v4") == "conflict"
    assert upload.ready_version == "v3"


def test_rotation_reuse_is_scoped_and_expiry_is_exclusive(capsys):
    state = run_example("s32-jwt-refresh-sessions")
    assert capsys.readouterr().out.strip() == "revoked True used 1"
    tablet = state["RefreshSession"]("a", expires_at=100)
    assert state["session"].revoked and not tablet.revoked
    assert tablet.rotate("unknown", "b", 11) == "denied"
    with pytest.raises(ValueError):
        tablet.rotate("a", "a", 12)
    assert tablet.rotate("a", "b", 99) == "rotated"
    with pytest.raises(ValueError):
        tablet.rotate("b", "a", 99)
    assert tablet.rotate("b", "c", 100) == "denied"
    assert tablet.current_digest == "b"
