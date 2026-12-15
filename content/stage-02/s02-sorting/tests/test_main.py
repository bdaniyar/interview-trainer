from main import sort_events

def test_descending_and_stable():
    rows = [
        {"id": "a", "created_at": 2}, {"id": "b", "created_at": 3},
        {"id": "c", "created_at": 3}, {"id": "d", "created_at": 1},
    ]
    result = sort_events(rows)
    assert [row["id"] for row in result] == ["b", "c", "a", "d"]
    assert result is not rows and [row["id"] for row in rows] == ["a", "b", "c", "d"]


def test_ties_keep_input_order_not_id_order():
    rows = [
        {"id": "a", "created_at": 2},
        {"id": "c", "created_at": 3},
        {"id": "b", "created_at": 3},
    ]
    assert [event["id"] for event in sort_events(rows)] == ["c", "b", "a"]
    assert [event["id"] for event in rows] == ["a", "c", "b"]


def test_preserves_complete_events():
    rows = [
        {"id": "a", "created_at": 1, "status": "pending"},
        {"id": "b", "created_at": 3, "status": "paid"},
    ]
    before = [row.copy() for row in rows]
    assert sort_events(rows) == [before[1], before[0]]
    assert rows == before


def test_short_inputs_also_get_a_new_list():
    for rows in ([], [{"id": "a", "created_at": 5}]):
        result = sort_events(rows)
        assert result == rows and result is not rows
