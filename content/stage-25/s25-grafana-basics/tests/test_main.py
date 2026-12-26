import pytest

from main import error_panel


def test_missing_measurements():
    data = error_panel([1, 2, 3], {1: 7}, {2: 0})
    assert data == [(1, None), (2, None), (3, None)]


def test_no_traffic_and_zero_errors():
    assert error_panel([6, 7], {6: 2, 7: 0}, {6: 0, 7: 0}) == [(6, 0), (7, None)]


def test_percentage_precision_and_selection():
    result = error_panel([3, 9], {3: 7, 9: 2, 2: 1}, {3: 1, 9: 2, 2: 1})
    assert result == [(3, pytest.approx(100 / 7)), (9, 100)]
    assert error_panel([], {0: 1}, {0: 1}) == []


def test_order_and_original_data():
    ticks = [8, 0, 8]
    totals = {0: 4, 8: 2}
    errors = {0: 1, 8: 1}
    assert error_panel(ticks, totals, errors) == [(8, 50), (0, 25), (8, 50)]
    assert ticks == [8, 0, 8]
    assert totals == {0: 4, 8: 2}
    assert errors == {0: 1, 8: 1}
