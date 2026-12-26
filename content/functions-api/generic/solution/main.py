from typing import Generic, TypeVar

T = TypeVar("T")


class Slot(Generic[T]):
    def __init__(self) -> None:
        self._values: list[T] = []

    def put(self, value: T) -> None:
        self._values = [value]

    def take(self) -> T:
        if not self._values:
            raise LookupError("empty")
        return self._values.pop()
