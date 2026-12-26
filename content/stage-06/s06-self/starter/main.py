from typing import Self


class Cursor:
    def __init__(self, offset: int) -> None:
        self.offset = offset

    @classmethod
    def start(cls):
        raise NotImplementedError

    def advance(self, rows: int):
        raise NotImplementedError


if __name__ == "__main__":
    class Export:
        def __init__(self) -> None:
            self.name = "data"

        def named(self, name: str) -> Self:
            self.name = name
            return self

    class CsvExport(Export):
        def filename(self) -> str:
            return self.name + ".csv"

    original = CsvExport()
    configured = original.named("orders")
    print(configured.filename())
    print(original.name, configured is original)

    try:
        print(Cursor.start().advance(3).advance(2).offset)
    except NotImplementedError:
        print("Позиция выгрузки — допиши код выше и повтори Run.")
