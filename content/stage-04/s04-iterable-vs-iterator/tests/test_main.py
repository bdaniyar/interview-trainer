import pytest

from main import first_or_default

def test_list(): assert first_or_default([3, 4]) == 3
def test_lazy():
    touched = []
    def values():
        touched.append(1); yield "first"
        touched.append(2); yield "second"
    assert first_or_default(values()) == "first" and touched == [1]
def test_empty(): assert first_or_default(iter(()), "none") == "none"


@pytest.mark.parametrize("first", [None, 0, ""])
def test_falsy_first_item_is_not_an_empty_source(first):
    items = iter([first, "next"])
    assert first_or_default(items, "missing") == first
    assert next(items) == "next"
