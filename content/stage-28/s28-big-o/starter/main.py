def linear_checks(allowed: list[str], names: list[str]) -> tuple[list[bool], int]:
    comparisons = 0
    result = []
    for name in names:
        found = False
        for candidate in allowed:
            comparisons += 1
            if name == candidate:
                found = True
                break
        result.append(found)
    return result, comparisons

keys = ["open", "closed", "pending", "confirmed"]
names = ["cancelled", "confirmed", "open"]
result, count = linear_checks(keys, names)
index = set(keys)
assert result == [name in index for name in names] == [False, True, True]
assert count == 4 + 4 + 1
print(f"Линейный вариант: {count} сравнений")
