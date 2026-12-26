def rollout(candidate, tested, approved, health, can_revert):
    raise NotImplementedError


import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE books(title TEXT)")
db.execute("INSERT INTO books VALUES ('Orbit')")


def old_reader():
    return db.execute("SELECT title FROM books").fetchone()[0]


print(old_reader())
db.execute("ALTER TABLE books RENAME COLUMN title TO name")
try:
    print(old_reader())
except sqlite3.OperationalError as error:
    print(error)
db.close()


if __name__ == "__main__":
    try:
        print(rollout("a1", "a1", True, False, False))
    except NotImplementedError:
        print("Допиши задание в начале main.py")
