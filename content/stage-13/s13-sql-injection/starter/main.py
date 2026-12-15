import sqlite3

queries = {
    "name": "SELECT id FROM authors WHERE display_name = ? ORDER BY display_name, id",
    "recent": "SELECT id FROM authors WHERE display_name = ? ORDER BY id DESC",
}

def search(connection, name, sort):
    if sort not in queries:
        raise ValueError("unsupported sort")
    return connection.execute(queries[sort], (name,)).fetchall()

with sqlite3.connect(":memory:") as connection:
    connection.execute("CREATE TABLE authors (id INTEGER, display_name TEXT)")
    connection.execute("INSERT INTO authors VALUES (?, ?)", (1, "O'Reilly"))
    assert search(connection, "O'Reilly", "name") == [(1,)]
    try:
        search(connection, "O'Reilly", "unknown")
    except ValueError:
        print("имя найдено, неизвестный порядок отклонён")
    else:
        raise AssertionError("sort must be validated")
