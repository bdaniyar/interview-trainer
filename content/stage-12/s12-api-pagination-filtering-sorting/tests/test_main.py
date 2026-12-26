import pytest

from main import orders_page


def test_filter_before_limit_and_stable_ties():
    rows = [(7, 30, "paid"), (5, 10, "paid"), (2, 30, "paid"),
            (9, 40, "new"), (1, 30, "paid")]
    before = rows.copy()
    first = orders_page(rows, "paid")
    assert first == ([1, 2], ("paid", 30, 2))
    assert orders_page(rows, "paid", after=first[1]) == ([7, 5], None)
    assert rows == before


def test_boundary_record_no_longer_exists():
    rows = [(9, 4, "new"), (8, 4, "new"), (2, 3, "new"), (1, 5, "new")]
    assert orders_page(rows, "new", after=("new", 4, 6)) == ([8, 9], ("new", 4, 9))


def test_empty_or_last_page():
    assert orders_page([], "new") == ([], None)
    assert orders_page([(1, 7, "void")], "new") == ([], None)
    assert orders_page([(5, 7, "new")], "new", after=("new", 7, 5)) == ([], None)
    assert orders_page([(4, 5, "new"), (8, 2, "other")], "new", limit=1) == ([4], None)


def test_limit_and_cursor_validation():
    for limit in [0, -1, 51, False, True, "2", 3.5]:
        with pytest.raises(ValueError):
            orders_page([], "paid", limit=limit)
    with pytest.raises(ValueError):
        orders_page([], "paid", after=("new", 3, 5))


def test_maximum_page_uses_last_returned_record():
    rows = [(i, i, "queued") for i in range(1, 52)]
    ids, cursor = orders_page(rows, "queued", limit=50)
    assert ids == list(range(51, 1, -1))
    assert cursor == ("queued", 2, 2)
    assert orders_page(rows, "queued", limit=1, after=cursor) == ([1], None)
