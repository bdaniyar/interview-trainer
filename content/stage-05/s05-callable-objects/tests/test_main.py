import pytest
from main import UploadBudget


def test_refusal_does_not_consume_or_reset():
    budget = UploadBudget(10)
    assert budget.remaining == 10
    assert budget(6) is True
    assert budget(5) is False
    assert budget.remaining == 4
    assert budget(4) is True
    assert budget.remaining == 0
    assert budget(1) is False


def test_zero_size_at_zero_limit():
    empty = UploadBudget(0)
    assert empty(0) is True
    assert empty(2) is False
    assert empty.remaining == 0


def test_negative_values():
    with pytest.raises(ValueError):
        UploadBudget(-1)
    budget = UploadBudget(12)
    assert budget(3) is True
    with pytest.raises(ValueError):
        budget(-4)
    assert budget.remaining == 9


def test_two_uploads():
    a = UploadBudget(7)
    assert a(5) is True
    b = UploadBudget(3)
    assert b(2) is True
    assert a.remaining == 2
    assert b.remaining == 1
    assert a(2) is True
    assert b(2) is False
