from collections.abc import Callable, Sequence


class Message:
    def __init__(self, code: str) -> None:
        self.code = code


class Refund(Message):
    pass


def deliver(items: Sequence[Refund], send: Callable[[Refund], str]) -> list[str]:
    return [send(item) for item in items]
