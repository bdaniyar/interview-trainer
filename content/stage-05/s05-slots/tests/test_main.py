import weakref

import pytest
from main import RetryTicket, Ticket


def test_inherited_and_independent_fields():
    a, b = Ticket("A"), RetryTicket("B", 0)
    assert isinstance(b, Ticket)
    assert (a.job_id, b.job_id, b.attempt) == ("A", "B", 0)
    b.job_id = "C"
    b.attempt += 1
    assert (a.job_id, b.job_id, b.attempt) == ("A", "C", 1)
    with pytest.raises(AttributeError):
        a.attempt = 3


def test_no_dict_or_extra_attributes():
    for item in (Ticket("a"), RetryTicket("b", 1)):
        assert not hasattr(item, "__dict__")
        with pytest.raises(AttributeError):
            item.atempt = 4


def test_observers():
    for item in (Ticket("a"), RetryTicket("b", 1)):
        assert weakref.ref(item)() is item
