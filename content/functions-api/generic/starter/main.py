from typing import Generic, TypeVar


Item = TypeVar("Item")


class Slot(Generic[Item]):
    def put(self, value):
        raise NotImplementedError

    def take(self):
        raise NotImplementedError


if __name__ == "__main__":
    T = TypeVar("T")

    class Lookup(Generic[T]):
        def __init__(self, rows: dict[int, T]) -> None:
            self.rows = rows

        def find(self, key: int) -> T | None:
            return self.rows.get(key)

    cities = Lookup[str]({1: "Астана"})
    seats = Lookup[int]({1: 0})
    city = cities.find(1)
    if city is not None:
        print(city.upper())
    print(seats.find(1), seats.find(2))

    try:
        s = Slot[int]()
        s.put(0)
        print(s.take())
    except NotImplementedError:
        print("Ячейка для одного значения — допиши код выше и повтори Run.")
