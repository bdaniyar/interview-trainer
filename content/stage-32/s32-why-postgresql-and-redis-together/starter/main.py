import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE community (id INTEGER PRIMARY KEY, title TEXT NOT NULL)")
db.execute("INSERT INTO community VALUES (1, 'Базы данных')")
cache = {1: "Базы данных"}
reads = 0

def title(community_id: int) -> str:
    global reads
    if community_id not in cache:
        reads += 1
        (value,) = db.execute("SELECT title FROM community WHERE id=?", (community_id,)).fetchone()
        cache[community_id] = value
    return cache[community_id]

assert title(1) == "Базы данных" and reads == 0
cache.clear()
assert title(1) == "Базы данных" and reads == 1
print("Кеш восстановлен из источника")
