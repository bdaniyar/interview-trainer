from typing import Self


class Cursor:
    def __init__(self, offset: int) -> None:
        self.offset = offset

    @classmethod
    def start(cls) -> Self:
        return cls(0)

    def advance(self, rows: int) -> Self:
        if rows < 0:
            raise ValueError("negative row count")
        self.offset += rows
        return self
