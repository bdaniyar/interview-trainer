from typing import Self, get_type_hints

import pytest
from main import Cursor


def test_hints_preserve_receiver_type():
    assert get_type_hints(Cursor.start)["return"] is Self
    assert get_type_hints(Cursor.advance)["return"] is Self


def test_factory_keeps_subclass_and_independence():
    class ExportCursor(Cursor):
        pass

    a = ExportCursor.start()
    b = ExportCursor.start()
    assert type(a) is type(b) is ExportCursor
    assert a is not b
    assert a.offset == b.offset == 0
    assert a.advance(7).advance(0) is a
    assert a.offset == 7
    assert b.offset == 0


def test_nonzero_offset_and_refusal():
    cur = Cursor(4)
    assert cur.advance(3) is cur
    with pytest.raises(ValueError):
        cur.advance(-1)
    assert cur.offset == 7
