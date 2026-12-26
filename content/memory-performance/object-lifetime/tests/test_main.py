import gc
import weakref

from main import release


def test_preserve_equal_but_distinct_and_do_not_clear_data():
    original = [1]
    other = [1]
    store = {"1": original, "2": other, "3": original}
    alias = store
    assert release(store, "3") == 2
    assert list(alias) == ["2"]
    assert alias["2"] is other
    assert original == other == [1]
    assert release(store, "3") == 0


def test_missing_and_empty_buffers():
    empty = []
    store = {"a": empty, "b": empty, "c": []}
    assert release(store, "missing") == 0
    assert len(store) == 3
    assert release(store, "a") == 2
    assert store == {"c": []}
    assert release({}, "a") == 0


def test_no_extra_owner():
    class Buffer:
        pass

    store = {"upload": Buffer()}
    watch = weakref.ref(store["upload"])
    assert release(store, "upload") == 1
    assert not store
    gc.collect()
    assert watch() is None
