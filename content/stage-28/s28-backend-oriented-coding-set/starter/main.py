from collections import Counter

def top_reasons(reasons: list[str], k: int) -> list[tuple[str, int]]:
    if k < 0:
        raise ValueError("k must be non-negative")
    counts = Counter(reasons)
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:k]

events = ["timeout", "busy", "timeout", "denied", "busy"]
assert top_reasons(events, 2) == [("busy", 2), ("timeout", 2)]
assert top_reasons(events, 0) == []
assert top_reasons([], 5) == []
assert len(top_reasons(events, 10)) == 3
print(top_reasons(events, 2))
