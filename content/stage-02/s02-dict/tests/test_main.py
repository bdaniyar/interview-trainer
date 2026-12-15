import pytest
from main import index_by_id

def test_builds_index():
    rows = [{"id": 2}, {"id": 1}]
    assert index_by_id(rows) == {2: rows[0], 1: rows[1]}
def test_duplicate():
    with pytest.raises(ValueError, match="duplicate id: 1"):
        index_by_id([{"id": 1}, {"id": 1}])
def test_empty(): assert index_by_id([]) == {}


def test_preserves_input_records():
    rows = [{"id": 12, "name": "North"}, {"id": 5, "name": "West"}]
    before = [record.copy() for record in rows]
    result = index_by_id(rows)
    assert rows == before
    assert result == {12: before[0], 5: before[1]}


def test_duplicate_after_a_different_id():
    with pytest.raises(ValueError, match="^duplicate id: 4$"):
        index_by_id([{"id": 4, "name": "North"}, {"id": 5}, {"id": 4, "name": "West"}])
