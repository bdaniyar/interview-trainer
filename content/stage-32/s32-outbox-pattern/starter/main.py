import sqlite3

db = sqlite3.connect(":memory:")
db.executescript("""
    CREATE TABLE orders(id INTEGER PRIMARY KEY);
    CREATE TABLE outbox(event_id TEXT PRIMARY KEY, order_id INTEGER);
    CREATE TABLE inbox(event_id TEXT PRIMARY KEY);
    CREATE TABLE notifications(event_id TEXT PRIMARY KEY);
""")

def place(order_id: int, *, rollback: bool = False) -> None:
    with db:
        db.execute("INSERT INTO orders VALUES (?)", (order_id,))
        db.execute("INSERT INTO outbox VALUES (?, ?)", (f"created-{order_id}", order_id))
        if rollback:
            raise ValueError("Проверка отката")

def receive(event_id: str, *, interrupt: bool = False) -> None:
    with db:
        inserted = db.execute("INSERT OR IGNORE INTO inbox VALUES (?)", (event_id,))
        if inserted.rowcount:
            if interrupt:
                raise RuntimeError("Сбой перед созданием уведомления")
            db.execute("INSERT INTO notifications VALUES (?)", (event_id,))

try:
    place(1, rollback=True)
except ValueError:
    pass
assert db.execute("SELECT * FROM orders").fetchall() == []
assert db.execute("SELECT * FROM outbox").fetchall() == []
place(2)
event_id, = db.execute("SELECT event_id FROM outbox").fetchone()
receive(event_id)
receive(event_id)
assert db.execute("SELECT event_id FROM notifications").fetchall() == [("created-2",)]
print(event_id, db.execute("SELECT COUNT(*) FROM notifications").fetchone()[0])
