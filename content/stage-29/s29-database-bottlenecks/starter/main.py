import sqlite3

with sqlite3.connect(":memory:") as db:
    db.executescript("""
        CREATE TABLE customer(id INTEGER PRIMARY KEY, name TEXT);
        CREATE TABLE orders(id INTEGER PRIMARY KEY, customer_id INTEGER);
        INSERT INTO customer VALUES (1, 'Мира'), (2, 'Дан');
        INSERT INTO orders VALUES (10, 1), (11, 2), (12, 1);
    """)
    statements = []
    db.set_trace_callback(statements.append)
    initial = [(order, db.execute("SELECT name FROM customer WHERE id=?", (owner,)).fetchone()[0])
               for order, owner in db.execute("SELECT id, customer_id FROM orders ORDER BY id")]
    first_count = len(statements)
    statements.clear()
    batched = db.execute("SELECT o.id, c.name FROM orders o JOIN customer c ON c.id=o.customer_id ORDER BY o.id").fetchall()
    assert initial == batched
    assert (first_count, len(statements)) == (4, 1)
    print(f"{first_count} SELECT → {len(statements)} SELECT")
