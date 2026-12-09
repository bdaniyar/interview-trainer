def can_book(available: int) -> bool:
    return available > 0

cases = [(1, True), (0, False), (-1, False)]
for available, expected in cases:
    assert can_book(available) is expected
incorrect = lambda available: available >= 0
assert incorrect(0) != dict(cases)[0]
print("Граница нуля отличает корректную проверку от мутации")
