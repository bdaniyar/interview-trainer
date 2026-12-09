import pytest

from main import resolve_handles

A = ("handbook", 2, "space", "a", "Index", 0, 10, 3)
B = ("notes", 6, "space", "b", "Roles", 11, 40, 4)


def test_original_order_and_objects():
    status, sources = resolve_handles([1, 0], [A, B], [A, B])
    assert status == "ok" and sources == (B, A)
    assert sources[0] is B and sources[1] is A


@pytest.mark.parametrize("handles", [[], [True], [1.0], ["0"], [-1], [2], [0,0], None, list(range(13))])
def test_invalid_handles(handles):
    assert resolve_handles(handles, [A, B], [A, B]) == ("invalid", ())


@pytest.mark.parametrize("index,value", [(1,3),(2,"v2"),(4,"Other"),(5,1),(6,11),(7,5)])
def test_full_source_identity(index, value):
    changed = list(A)
    changed[index] = value
    assert resolve_handles([0], [A], [tuple(changed)]) == ("stale", ())


def test_no_partial_result_when_one_source_removed():
    assert resolve_handles([0,1], [A,B], [A]) == ("stale", ())
