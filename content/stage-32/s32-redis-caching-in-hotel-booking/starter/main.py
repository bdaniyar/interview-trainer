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
