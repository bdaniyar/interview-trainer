from typing import TypeVar, get_type_hints

import pytest
from main import Slot


def test_one_parameter_for_both_methods():
    item, = Slot.__parameters__
    assert isinstance(item, TypeVar)
    put = get_type_hints(Slot.put)
    assert put["value"] is item
    assert put["return"] is type(None)
    assert get_type_hints(Slot.take)["return"] is item


def test_consume_only_last_value():
    slot = Slot[list]()
    with pytest.raises(LookupError):
        slot.take()
    slot.put([1])
    value = []
    assert slot.put(value) is None
    assert slot.take() is value
    with pytest.raises(LookupError):
        slot.take()


def test_none_is_data_and_slots_are_independent():
    a = Slot[str | None]()
    b = Slot[int]()
    a.put(None)
    b.put(0)
    assert a.take() is None
    with pytest.raises(LookupError):
        a.take()
    assert b.take() == 0
    b.put(7)
    assert b.take() == 7
