def expand(db):
    columns = db.execute("PRAGMA table_info(orders)").fetchall()
    if not any(column[1] == "note" for column in columns):
        db.execute("ALTER TABLE orders ADD COLUMN note TEXT")
