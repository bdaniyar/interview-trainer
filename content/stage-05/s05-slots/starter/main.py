class Ticket:
    def __init__(self, job_id):
        raise NotImplementedError


class RetryTicket(Ticket):
    def __init__(self, job_id, attempt):
        raise NotImplementedError


if __name__ == "__main__":
    class Event:
        __slots__ = ("code",)

        def __init__(self, code):
            self.code = code

    class TraceEvent(Event):
        pass

    for event in (Event(1), TraceEvent(1)):
        event.code = 2
        print(type(event).__name__, event.code)
        try:
            event.trace = "abc"
        except AttributeError:
            print("нет поля")
        else:
            print(event.trace)

    try:
        item = RetryTicket("a", 1)
        item.attempt += 1
        print(item.job_id, item.attempt)
    except NotImplementedError:
        print("Билет очереди — допиши код выше и повтори Run.")
