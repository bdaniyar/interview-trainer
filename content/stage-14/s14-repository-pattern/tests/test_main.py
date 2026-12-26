import sqlite3

import pytest

from main import latest_paid


@pytest.fixture
def db():
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE payments (id INTEGER PRIMARY KEY, account TEXT, "
        "room INTEGER, day INTEGER, status TEXT)"
    )
    conn.executemany("INSERT INTO payments VALUES (?, ?, ?, ?, ?)", [
        (15, "O'Neil", 2, 4, "paid"),
        (3, "O'Neil", 2, 8, "paid"),
        (6, "O'Neil", 2, 8, "paid"),
        (7, "O'Neil", 2, 9, "new"),
        (13, "O'Neil", 3, 12, "paid"),
        (14, "b", 2, 11, "paid"),
        (22, "c", 2, 13, "new"),
    ])
    conn.commit()
    yield conn
    conn.close()


def test_filter_and_tie_break(db):
    assert latest_paid(db, "O'Neil", 2) == 6
    assert latest_paid(db, "O'Neil", 3) == 13
    assert latest_paid(db, "b", 2) == 14


def test_no_cross_account_result(db):
    assert latest_paid(db, "c", 2) is None
    assert latest_paid(db, "b", 3) is None
    assert latest_paid(db, "other", 2) is None


def test_caller_can_rollback(db):
    db.execute("INSERT INTO payments VALUES (0, 'b', 4, 9, 'paid')")
    writes = db.total_changes
    assert latest_paid(db, "b", 4) == 0
    assert db.total_changes == writes and db.in_transaction
    db.rollback()
    assert db.execute("SELECT count(*) FROM payments WHERE id = 0").fetchone() == (0,)


def test_database_error_is_not_a_missing_payment(db):
    db.execute("DROP TABLE payments")
    with pytest.raises(sqlite3.OperationalError):
        latest_paid(db, "b", 2)
