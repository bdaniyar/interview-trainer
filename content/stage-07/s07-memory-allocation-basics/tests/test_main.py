import gc
import weakref

import pytest
from main import batches


def test_no_prefetch_and_no_mutation():
    seen = []

    def source():
        for n in range(5):
            seen.append(n)
            yield n

    stream = batches(source(), 2)
    assert iter(stream) is stream
    assert seen == []
    first = next(stream)
    assert seen == [0, 1]
    assert list(stream) == [[2, 3], [4]]
    assert first == [0, 1]


def test_empty_exact_and_repeated_records():
    obj = []
    assert list(batches([], 1)) == []
    result = list(batches(iter([obj, obj]), 1))
    assert result == [[obj], [obj]]
    assert result[0] is not result[1]
    assert result[0][0] is result[1][0] is obj


def test_validation_and_source_failure():
    error = RuntimeError("unavailable")

    def broken():
        raise error
        yield

    for size in (0, -1):
        with pytest.raises(ValueError):
            list(batches(broken(), size))
    with pytest.raises(RuntimeError) as caught:
        next(batches(broken(), 1))
    assert caught.value is error


def test_no_history_of_processed_batches():
    class Row:
        pass

    stream = batches((Row() for _ in range(9)), 2)
    first = next(stream)
    watch = weakref.ref(first[0])
    del first
    next(stream)
    next(stream)
    gc.collect()
    assert watch() is None
