import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
    CREATE TABLE inventory(id INTEGER PRIMARY KEY, available INTEGER CHECK(available >= 0));
    CREATE TABLE booking(id TEXT PRIMARY KEY);
    INSERT INTO inventory VALUES (1, 1);
""")

def reserve(booking_id: str) -> bool:
    with db:
        updated = db.execute("UPDATE inventory SET available=available-1 WHERE id=1 AND available>0")
        if updated.rowcount == 0:
            return False
        db.execute("INSERT INTO booking VALUES (?)", (booking_id,))
    return True

assert reserve("a") and not reserve("b")
assert db.execute("SELECT available FROM inventory WHERE id=1").fetchone() == (0,)
assert db.execute("SELECT id FROM booking").fetchall() == [("a",)]
with db:
    db.execute("UPDATE inventory SET available=1 WHERE id=1")
try:
    reserve("a")
except sqlite3.IntegrityError:
    pass
else:
    raise AssertionError("Повтор без idempotency слоя должен нарушить уникальность")
assert db.execute("SELECT available FROM inventory WHERE id=1").fetchone() == (1,)
print("Один слот, одна запись, отказ INSERT откатил списание")
