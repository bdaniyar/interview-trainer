import gc
import weakref

import pytest
from main import PreviewCache


class Preview:
    def __bool__(self):
        return False


def test_reuse_falsey_object_and_separate_storage():
    calls = []

    def load(key):
        calls.append(key)
        return Preview()

    cache = PreviewCache()
    a = cache.get_or_load("a", load)
    b = cache.get_or_load("b", load)
    assert b is not a
    assert cache.get_or_load("a", load) is a
    assert PreviewCache().get_or_load("a", load) is not a
    assert calls == ["a", "b", "a"]


def test_no_ownership_and_reloading():
    cache = PreviewCache()
    calls = []

    def load(key):
        calls.append(key)
        return Preview()

    obj = cache.get_or_load("doc", load)
    watch = weakref.ref(obj)
    del obj
    gc.collect()
    assert watch() is None
    assert isinstance(cache.get_or_load("doc", load), Preview)
    assert calls == ["doc", "doc"]


def test_failed_load_can_retry():
    cache = PreviewCache()
    error = RuntimeError("offline")

    def fail(key):
        raise error

    with pytest.raises(RuntimeError) as caught:
        cache.get_or_load("report", fail)
    assert caught.value is error
    assert isinstance(cache.get_or_load("report", lambda key: Preview()), Preview)
