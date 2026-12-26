from collections import UserDict
from threading import Lock

import pytest

from main import take


class Guard:
    def __init__(self):
        self.lock = Lock()
        self.epoch = 0

    def acquire(self, blocking=True, timeout=-1):
        # Fail fast on recursive acquisition instead of waiting for the sandbox timeout.
        assert not self.lock.locked(), "Повторный захват обычного Lock"
        assert self.lock.acquire(blocking, timeout)
        self.epoch += 1
        return True

    def release(self):
        self.lock.release()

    def __enter__(self):
        return self.acquire()

    def __exit__(self, *exc):
        self.release()

    def locked(self):
        return self.lock.locked()


class Observed(UserDict):
    def __init__(self, guard, left, fail=False):
        super().__init__()
        self.guard = guard
        self.data["left"] = left
        self.reads = []
        self.fail = fail

    def __getitem__(self, key):
        assert self.guard.locked(), "Доступ к общему остатку без защиты"
        self.reads.append(self.guard.epoch)
        return super().__getitem__(key)

    def __setitem__(self, key, value):
        assert self.guard.locked()
        assert self.reads and all(epoch == self.guard.epoch for epoch in self.reads)
        if self.fail:
            raise OSError("запись не выполнена")
        super().__setitem__(key, value)


def test_one_atomic_step():
    guard = Guard()
    stock = Observed(guard, 11)
    assert take(stock, guard, 6) is True
    assert stock.data == {"left": 5}
    assert not guard.locked()


def test_refusal_keeps_stock_and_unlocks():
    guard = Guard()
    stock = Observed(guard, 2)
    assert take(stock, guard, 3) is False
    assert stock.data == {"left": 2}
    assert not guard.locked()


def test_exact_amount_and_empty_stock():
    guard = Lock()
    stock = {"left": 7}
    assert take(stock, guard, 7) is True
    assert not guard.locked()
    assert take(stock, guard, 1) is False
    assert not guard.locked() and stock == {"left": 0}


def test_failure_unlocks():
    guard = Guard()
    with pytest.raises(OSError):
        take(Observed(guard, 5, fail=True), guard, 1)
    assert not guard.locked()
