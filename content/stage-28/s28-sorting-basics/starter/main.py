rows = [
    {"id": "A", "priority": 3},
    {"id": "B", "priority": 1},
    {"id": "C", "priority": 3},
]
ordered = sorted(rows, key=lambda row: row["priority"], reverse=True)
assert [row["id"] for row in ordered] == ["A", "C", "B"]
assert [row["id"] for row in rows] == ["A", "B", "C"]
rows.sort(key=lambda row: (-row["priority"], row["id"]))
assert [row["id"] for row in rows] == ["A", "C", "B"]
print([row["id"] for row in ordered])
