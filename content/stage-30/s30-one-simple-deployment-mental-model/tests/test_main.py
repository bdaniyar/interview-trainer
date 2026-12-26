import sqlite3

import pytest

from main import expand


@pytest.fixture
def db():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, total INTEGER NOT NULL)")
    yield conn
    conn.close()


def test_existing_rows_and_old_writer(db):
    db.executemany("INSERT INTO orders(id, total) VALUES (?, ?)", [(8, 10), (3, 0)])
    expand(db)
    db.execute("INSERT INTO orders(id, total) VALUES (9, 45)")
    assert db.execute("SELECT id, total, note FROM orders ORDER BY id").fetchall() == [
        (3, 0, None), (8, 10, None), (9, 45, None)
    ]
    columns = {row[1]: row for row in db.execute("PRAGMA table_info(orders)")}
    assert set(columns) == {"id", "total", "note"}
    assert columns["note"][2].upper() == "TEXT"
    assert columns["note"][3:5] == (0, None)
    assert columns["id"][5] == 1 and columns["total"][3] == 1


def test_repeat_preserves_new_writer_data(db):
    expand(db)
    db.execute("INSERT INTO orders(id, total, note) VALUES (12, 5, 'paid')")
    expand(db)
    assert db.execute("SELECT id, total FROM orders").fetchall() == [(12, 5)]
    assert db.execute("SELECT note FROM orders").fetchall() == [("paid",)]


def test_explicit_transaction_remains_owned_by_caller(db):
    db.execute("BEGIN")
    expand(db)
    assert db.in_transaction
    db.rollback()
    assert [row[1] for row in db.execute("PRAGMA table_info(orders)")] == ["id", "total"]


def test_missing_table_is_not_a_success(db):
    db.execute("DROP TABLE orders")
    with pytest.raises(sqlite3.Error):
        expand(db)
