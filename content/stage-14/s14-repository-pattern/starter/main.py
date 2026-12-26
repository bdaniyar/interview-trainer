def latest_paid(db, account, room):
    raise NotImplementedError


import sqlite3


class Stays:
    def __init__(self, db):
        self.db = db

    def next_day(self, guest, start):
        row = self.db.execute(
            "SELECT day FROM stays WHERE guest = ? AND day >= ? "
            "ORDER BY day LIMIT 1", (guest, start)
        ).fetchone()
        return None if row is None else row[0]


if __name__ == "__main__":
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE stays (guest TEXT, day INTEGER)")
    db.executemany("INSERT INTO stays VALUES (?, ?)", [("a", 2), ("b", 3), ("a", 5)])
    stays = Stays(db)
    print(stays.next_day("a", 3))
    print(stays.next_day("b", 4))
    db.close()


if __name__ == "__main__":
    try:
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE payments (id INTEGER PRIMARY KEY, account TEXT, room INTEGER, day INTEGER, status TEXT)")
        db.executemany("INSERT INTO payments VALUES (?, ?, ?, ?, ?)", [(8, "a", 4, 2, "paid"), (9, "a", 4, 3, "new")])
        print(latest_paid(db, "a", 4))
        db.close()
    except NotImplementedError:
        print("Допиши задание в начале main.py")
