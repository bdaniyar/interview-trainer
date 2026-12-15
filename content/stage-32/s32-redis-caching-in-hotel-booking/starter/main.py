from datetime import date

def search_key(location: str, check_in: date, check_out: date) -> tuple[str, str, str, str]:
    if check_out <= check_in:
        raise ValueError("Период должен быть положительным")
    return ("hotel-search:v1", location.strip().casefold(), check_in.isoformat(), check_out.isoformat())

first = search_key(" Астана ", date(2026, 12, 10), date(2026, 12, 12))
same = search_key("астана", date(2026, 12, 10), date(2026, 12, 12))
other = search_key("Астана", date(2026, 12, 11), date(2026, 12, 12))
assert first == same and first != other
print(first)
cache = {}

def search(key, now, available):
    if key not in cache or now >= cache[key][1]:
        cache[key] = (available, now + 60)
    return cache[key][0]

print(search(first, 0, 1))
available = 0  # В момент 10 заняли последнее место.
print(search(same, 59, available), search(same, 60, available))
