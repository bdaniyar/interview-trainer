import pytest

from main import route_read


@pytest.mark.parametrize("task,completed,expected", [
    ("note", (), "search_notes"), ("booking", (), "get_booking_summary"),
    ("review", (), "search_notes"), ("review", ("search_notes",), "get_booking_summary"),
    ("review", ("get_booking_summary",), "search_notes"),
    ("review", ("get_booking_summary", "search_notes"), "finish"),
    ("note", ("search_notes",), "finish"),
    ("write", (), "unsupported"),
    ("note", ("get_booking_summary",), "invalid"),
    ("booking", ("get_booking_summary","get_booking_summary"), "invalid"),
])
def test_cases(task,completed,expected):
    assert route_read(task,completed) == expected
