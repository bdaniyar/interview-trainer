import pytest
from main import audit, label


def test_labelling_preserves_class():
    class ExportCSV:
        pass

    assert label(ExportCSV) is ExportCSV
    assert ExportCSV.event_name == "ExportCSV"


def test_forwarding_and_separate_instances():
    calls = []

    @label
    class Upload:
        def __init__(self):
            self.events = []

        @audit
        def write(self, *parts, limit):
            calls.append((self, parts, limit))
            return self

    a, b = Upload(), Upload()
    assert a.write.__name__ == "write"
    assert a.write(2, 3, limit=0) is a
    assert b.write(limit=1) is b
    assert a.write(4, limit=5) is a
    assert calls == [(a, (2, 3), 0), (b, (), 1), (a, (4,), 5)]
    assert a.events == [("Upload", "write")] * 2
    assert b.events == [("Upload", "write")]


def test_attempt_visible_even_on_error():
    error = ValueError("empty")
    calls = []

    class Sender:
        event_name = "mail"

        @audit
        def send(self):
            calls.append(list(self.events))
            raise error

    obj = Sender()
    obj.events = []
    with pytest.raises(ValueError) as caught:
        obj.send()
    assert caught.value is error
    assert calls == [[("mail", "send")]]
    assert obj.events == [("mail", "send")]
