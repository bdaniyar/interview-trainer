events = ["e3", "e1", "e3", "e2", "e1"]
counts: dict[str, int] = {}
first_seen: list[str] = []
for event_id in events:
    if event_id not in counts:
        first_seen.append(event_id)
    counts[event_id] = counts.get(event_id, 0) + 1
assert first_seen == ["e3", "e1", "e2"]
assert counts == {"e3": 2, "e1": 2, "e2": 1}
print(first_seen, counts)
