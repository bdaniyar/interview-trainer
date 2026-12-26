from copy import deepcopy

from main import incident_ids


def event(name, at, route="/a", release="r1", environment="staging"):
    return {"id": name, "route": route, "release": release,
            "environment": environment, "time": at, "extra": "ignored"}


def test_window_edges():
    items = [event(str(i), i) for i in range(9, 13)]
    assert incident_ids(items, "/a", "r1", "staging", 10, 12) == ["10", "11"]
    assert incident_ids(items, "/a", "r1", "staging", 10, 10) == []


def test_only_matching_context():
    items = [event("w", 3, route="/ab"), event("x", 3, release="r12"),
             event("y", 3, environment="lab"), event("z", 3)]
    assert incident_ids(items, "/a", "r1", "staging", 0, 4) == ["z"]
    assert incident_ids(items, "/a", "r1", "lab", 0, 4) == ["y"]
    assert incident_ids(items, "/ab", "r1", "staging", 0, 4) == ["w"]
    assert incident_ids(items, "/a", "r12", "staging", 0, 4) == ["x"]


def test_preserves_input_and_order():
    items = [event("z", 5), event("c", 3), event("b", 5)]
    before = deepcopy(items)
    assert incident_ids(items, "/a", "r1", "staging", 3, 6) == ["z", "c", "b"]
    assert items == before
    assert incident_ids([], "/a", "r1", "lab", 3, 6) == []
