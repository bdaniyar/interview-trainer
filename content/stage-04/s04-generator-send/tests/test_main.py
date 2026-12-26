import pytest
from main import meter


def test_accumulate_and_finish():
    counter = meter()
    assert next(counter) == 0
    assert counter.send(5) == 5
    assert counter.send(0) == 5
    assert counter.send(6) == 11
    with pytest.raises(StopIteration) as end:
        counter.send(None)
    assert end.value.value == 11
    with pytest.raises(StopIteration):
        next(counter)


def test_empty_and_independent():
    a, b = meter(), meter()
    assert a.send(None) == 0
    assert next(b) == 0
    assert b.send(9) == 9
    with pytest.raises(StopIteration) as end:
        a.send(None)
    assert end.value.value == 0
    assert b.send(1) == 10


def test_bad_input_ends_exchange():
    counter = meter()
    next(counter)
    with pytest.raises(ValueError):
        counter.send(-1)
    with pytest.raises(StopIteration):
        next(counter)
