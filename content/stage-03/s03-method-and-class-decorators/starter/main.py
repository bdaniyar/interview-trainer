from functools import wraps


def label(cls):
    raise NotImplementedError


def audit(method):
    raise NotImplementedError


if __name__ == "__main__":
    def report_type(cls):
        print("тип", cls.__name__)
        cls.format = "csv"
        return cls

    def trace(method):
        @wraps(method)
        def wrapper(self, *args, **kwargs):
            print("вызов", method.__name__)
            return method(self, *args, **kwargs)
        return wrapper

    @report_type
    class Report:
        @trace
        def render(self, rows):
            return self.format, rows

    report = Report()
    print(report.render.__name__)
    print(report.render(3))
    print(report.render(rows=0))

    try:
        @label
        class Job:
            @audit
            def save(self, size):
                return size

        job = Job()
        job.events = []
        print(job.save(size=0), job.events)
    except NotImplementedError:
        print("Журнал попыток — допиши код выше и повтори Run.")
