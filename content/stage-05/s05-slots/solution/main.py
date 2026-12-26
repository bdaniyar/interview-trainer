class Ticket:
    __slots__ = ("job_id", "__weakref__")

    def __init__(self, job_id):
        self.job_id = job_id


class RetryTicket(Ticket):
    __slots__ = ("attempt",)

    def __init__(self, job_id, attempt):
        super().__init__(job_id)
        self.attempt = attempt
