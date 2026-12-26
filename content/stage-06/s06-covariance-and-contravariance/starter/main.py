from collections.abc import Callable, Sequence


class Message:
    def __init__(self, code: str) -> None:
        self.code = code


class Refund(Message):
    pass


def deliver(items, send):
    raise NotImplementedError


if __name__ == "__main__":
    class Event:
        name = "event"

    class Payment(Event):
        name = "paid"
        amount = 10

    def log(event: Event) -> str:
        return event.name

    def publish(items: Sequence[Payment], send: Callable[[Payment], str]) -> None:
        for item in items:
            print(send(item))

    payments = [Payment(), Payment()]
    events: Sequence[Event] = payments
    print(len(events))
    publish(payments, log)

    try:
        def get_code(message: Message) -> str:
            return message.code

        print(deliver((Refund("r7"),), get_code))
    except NotImplementedError:
        print("Доставка возвратов — допиши код выше и повтори Run.")
