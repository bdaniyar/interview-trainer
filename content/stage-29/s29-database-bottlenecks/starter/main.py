import sqlite3


def compare(db):
    statements = []
    db.set_trace_callback(statements.append)
    initial = []
    for order, owner in db.execute("SELECT id, customer_id FROM orders ORDER BY id"):
        name, = db.execute("SELECT name FROM customer WHERE id=?", (owner,)).fetchone()
        initial.append((order, name))
    first_count = len(statements)
    statements.clear()
    batched = db.execute("SELECT o.id, c.name FROM orders o JOIN customer c ON c.id=o.customer_id ORDER BY o.id").fetchall()
    db.set_trace_callback(None)
    assert initial == batched
    assert (first_count, len(statements)) == (len(initial) + 1, 1)
    return batched, first_count, len(statements)


with sqlite3.connect(":memory:") as db:
    db.executescript("""
        CREATE TABLE customer(id INTEGER PRIMARY KEY, name TEXT);
        CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INTEGER);
        INSERT INTO customer VALUES (1, 'Мира'), (2, 'Дан');
        INSERT INTO orders VALUES (10, 1), (11, 2), (12, 1);
    """)
    rows, first_count, joined_count = compare(db)
    print(rows)
    print(f"{first_count} SELECT → {joined_count} SELECT")
db.close()
