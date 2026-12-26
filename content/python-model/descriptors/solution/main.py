class Window:
    def __init__(self, start, end):
        self._validate(start, end)
        self._start = start
        self._end = end

    @staticmethod
    def _validate(start, end):
        if not 0 <= start < end <= 1440:
            raise ValueError("invalid window")

    @property
    def start(self):
        return self._start

    @start.setter
    def start(self, value):
        self._validate(value, self._end)
        self._start = value

    @property
    def end(self):
        return self._end

    @end.setter
    def end(self, value):
        self._validate(self._start, value)
        self._end = value

    @property
    def duration(self):
        return self.end - self.start
