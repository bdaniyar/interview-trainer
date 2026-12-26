def expand(db):
    raise NotImplementedError


import sqlite3


if __name__ == "__main__":
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE guests (name TEXT)")
    db.execute("INSERT INTO guests(name) VALUES ('Ada')")
    db.execute("ALTER TABLE guests ADD COLUMN zone TEXT")
    db.execute("INSERT INTO guests(name, zone) VALUES ('Dan', 'UTC')")
    print(db.execute("SELECT name, zone FROM guests ORDER BY name").fetchall())
    print(db.execute("SELECT name FROM guests ORDER BY name").fetchall())
    db.close()


if __name__ == "__main__":
    try:
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, total INTEGER NOT NULL)")
        db.execute("INSERT INTO orders(id, total) VALUES (1, 80)")
        expand(db)
        print(db.execute("SELECT id, total, note FROM orders").fetchone())
        db.close()
    except NotImplementedError:
        print("Допиши задание в начале main.py")
