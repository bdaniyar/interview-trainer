import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE community (id INTEGER PRIMARY KEY, title TEXT NOT NULL)")
db.execute("INSERT INTO community VALUES (1, 'Базы данных')")
cache = {1: "Базы данных"}
reads = 0

def title(community_id: int) -> str | None:
    global reads
    if community_id not in cache:
        reads += 1
        row = db.execute("SELECT title FROM community WHERE id=?", (community_id,)).fetchone()
        if row is None:
            return None
        cache[community_id] = row[0]
    return cache[community_id]

assert title(1) == "Базы данных" and reads == 0
cache.clear()
assert title(1) == "Базы данных" and reads == 1
print(title(1), title(2), sorted(cache))
