from collections.abc import Callable, Iterable

def transform(values: Iterable[int], operation: Callable[[int], str]) -> list[str]:
    return [operation(value) for value in values]

def receipt(number: int) -> str:
    return f"R-{number}"

ids = (number for number in (7, 9))
print(transform(ids, receipt))
print(transform(ids, receipt))
