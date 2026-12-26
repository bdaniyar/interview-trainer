import pytest
from main import Window


def test_boundaries_and_independent_windows():
    a = Window(0, 1440)
    b = Window(9, 10)
    assert a.duration == 1440
    a.end = 2
    assert a.duration == 2
    a.start = 1
    assert (a.start, a.end, a.duration) == (1, 2, 1)
    assert (b.start, b.end, b.duration) == (9, 10, 1)
    b.end = 1440
    b.start = 0
    assert b.duration == 1440


def test_reject_invalid_initial_interval():
    for start, end in [(-1, 5), (9, 9), (1, 1441), (10, 9)]:
        with pytest.raises(ValueError):
            Window(start, end)


def test_invalid_update_preserves_both_boundaries():
    w = Window(10, 30)
    for field, value in [
        ("start", 30), ("end", 10), ("start", 31),
        ("end", 9), ("start", -1), ("end", 1441),
    ]:
        with pytest.raises(ValueError):
            setattr(w, field, value)
        assert (w.start, w.end, w.duration) == (10, 30, 20)


def test_duration_read_only():
    w = Window(20, 25)
    with pytest.raises(AttributeError):
        w.duration = 7
    assert w.duration == 5
