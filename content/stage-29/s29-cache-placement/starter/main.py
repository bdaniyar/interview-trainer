database = {42: "Завтрак включён"}
cache: dict[int, tuple[str, int]] = {}
reads = 0

def public_description(hotel_id: int, now: int) -> str:
    global reads
    entry = cache.get(hotel_id)
    if entry is not None and now < entry[1]:
        return entry[0]
    reads += 1
    text = database[hotel_id]
    cache[hotel_id] = (text, now + 10)
    return text

def commit_update(hotel_id: int, description: str) -> None:
    database[hotel_id] = description
    cache.pop(hotel_id, None)

assert public_description(42, 10) == public_description(42, 12) == "Завтрак включён"
assert reads == 1
commit_update(42, "Завтрак по запросу")
assert public_description(42, 13) == "Завтрак по запросу" and reads == 2
assert public_description(42, 23) == "Завтрак по запросу" and reads == 3
print(f"Чтений источника: {reads}")
