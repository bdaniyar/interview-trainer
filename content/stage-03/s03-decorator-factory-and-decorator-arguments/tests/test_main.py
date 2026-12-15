import pytest
from main import retry

def test_retry_then_success():
    retries = []
    @retry(3, (ValueError,), retries.append)
    def work():
        if len(retries) < 2: raise ValueError("temporary")
        return "ok"
    assert work() == "ok" and retries == [1, 2]
def test_last_error():
    @retry(2, (ValueError,))
    def work(): raise ValueError("boom")
    with pytest.raises(ValueError, match="boom"): work()
def test_permanent_not_retried():
    @retry(3, (ValueError,))
    def work(): raise TypeError("bad")
    with pytest.raises(TypeError): work()


def test_unlisted_error_does_not_repeat_work():
    calls = []
    retries = []

    @retry(3, (ValueError,), retries.append)
    def save(item):
        calls.append(item)
        raise TypeError("invalid item")

    with pytest.raises(TypeError):
        save(7)
    assert calls == [7]
    assert retries == []


def test_rejects_nonpositive_attempts_at_creation():
    for attempts in (0, -1):
        with pytest.raises(ValueError):
            retry(attempts)


def test_no_retry_callback_after_last_failure():
    retries = []
    failures = []

    @retry(2, (ValueError,), retries.append)
    def save():
        error = ValueError("temporary")
        failures.append(error)
        raise error

    with pytest.raises(ValueError) as caught:
        save()
    assert len(failures) == 2
    assert caught.value is failures[-1]
    assert retries == [1]


def test_preserves_arguments_on_retry():
    calls = []

    @retry(2, (ValueError,))
    def send(item, *, tag):
        calls.append((item, tag))
        if len(calls) == 1:
            raise ValueError("temporary")
        return tag

    assert send(8, tag="new") == "new"
    assert calls == [(8, "new"), (8, "new")]


def test_retries_type_error_by_default_and_when_explicit():
    for decorate in (retry(2), retry(2, (TypeError,))):
        calls = []

        @decorate
        def work():
            calls.append("call")
            if len(calls) == 1:
                raise TypeError("temporary")
            return 42

        assert work() == 42
        assert calls == ["call", "call"]
