import pytest

from main import notify


def test_registration_changes_only_affect_next_event():
    log = []

    def replace(event):
        log.append(("old", event))
        listeners[:] = [lambda item: log.append(("new", item))]

    listeners = [replace, lambda item: log.append(("tail", item))]
    assert notify(listeners, 7) == []
    assert notify(listeners, 8) == []
    assert log == [("old", 7), ("tail", 7), ("new", 8)]


def test_duplicates_and_empty_list():
    assert notify([], None) == []
    log = []
    handler = log.append
    event = object()
    listeners = [handler, handler]
    assert notify(listeners, event) == []
    assert log == [event, event]
    assert listeners == [handler, handler]


def test_errors_do_not_cancel_later_calls():
    log = []

    def broken(event):
        log.append("first")
        raise ValueError

    def unavailable(event):
        log.append("second")
        raise OSError

    assert notify([broken, log.append, unavailable, log.append], 19) == [0, 2]
    assert log == ["first", 19, "second", 19]


def test_interrupt_is_not_swallowed():
    def stop(event):
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        notify([stop], 1)
