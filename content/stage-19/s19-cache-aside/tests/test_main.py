from unittest.mock import Mock, call

import pytest

from main import capacity


class Cache:
    def __init__(self):
        self.data = {}
        self.events = []

    def get(self, key):
        self.events.append(("get", key))
        return self.data.get(key)

    def set(self, key, value, ex):
        self.events.append(("set", key, value, ex))
        self.data[key] = value


def test_zero_is_a_valid_hit():
    cache = Cache()
    cache.data["capacity:v1:3:11"] = 0
    load = Mock(return_value=9)
    assert capacity(cache, 3, 11, load) == 0
    load.assert_not_called()
    assert cache.events == [("get", "capacity:v1:3:11")]


def test_isolated_keys_expiring_writes_and_stale_copy():
    cache = Cache()
    load = Mock(side_effect=[0, 8, 2])
    assert capacity(cache, 1, 23, load) == 0
    assert capacity(cache, 12, 3, load) == 8
    assert capacity(cache, 12, 23, load) == 2
    assert capacity(cache, 1, 23, load) == 0
    assert capacity(cache, 12, 23, load) == 2
    assert load.call_args_list == [call(1, 23), call(12, 3), call(12, 23)]
    assert cache.events == [
        ("get", "capacity:v1:1:23"), ("set", "capacity:v1:1:23", 0, 30),
        ("get", "capacity:v1:12:3"), ("set", "capacity:v1:12:3", 8, 30),
        ("get", "capacity:v1:12:23"), ("set", "capacity:v1:12:23", 2, 30),
        ("get", "capacity:v1:1:23"), ("get", "capacity:v1:12:23"),
    ]


def test_missing_record_then_creation():
    cache = Cache()
    load = Mock(side_effect=[None, 4])
    assert capacity(cache, 9, 1, load) is None
    assert cache.events == [("get", "capacity:v1:9:1")]
    assert capacity(cache, 9, 1, load) == 4
    assert cache.data == {"capacity:v1:9:1": 4}


def test_read_timeout_skips_fill():
    cache = Mock()
    cache.get.side_effect = TimeoutError
    load = Mock(return_value=2)
    assert capacity(cache, 2, 5, load) == 2
    cache.get.assert_called_once_with("capacity:v1:2:5")
    cache.set.assert_not_called()
    load.assert_called_once_with(2, 5)


def test_write_timeout_keeps_fetched_value():
    cache = Mock()
    cache.get.return_value = None
    cache.set.side_effect = TimeoutError
    load = Mock(return_value=7)
    assert capacity(cache, 2, 5, load) == 7
    assert cache.set.call_count == 1
    load.assert_called_once_with(2, 5)


def test_loader_timeout_propagates():
    for timeout_on_read in (True, False):
        cache = Mock()
        cache.get.return_value = None
        if timeout_on_read:
            cache.get.side_effect = TimeoutError
        load = Mock(side_effect=TimeoutError)
        with pytest.raises(TimeoutError):
            capacity(cache, 4, 7, load)
        load.assert_called_once_with(4, 7)
        cache.set.assert_not_called()


def test_other_cache_errors_propagate():
    for operation in ("get", "set"):
        cache = Mock()
        cache.get.return_value = None
        getattr(cache, operation).side_effect = ValueError
        with pytest.raises(ValueError):
            capacity(cache, 1, 1, lambda hotel, room: 6)
