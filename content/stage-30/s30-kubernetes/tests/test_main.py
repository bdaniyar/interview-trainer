from copy import deepcopy

from main import targets


def test_all_constraints_and_stable_order():
    selector = {"role": "web", "zone": "a"}
    pods = [
        {"name": "z", "labels": {"role": "web", "zone": "a", "rev": "1"}, "ready": True},
        {"name": "b", "labels": {"role": "web", "zone": "b"}, "ready": True},
        {"name": "c", "labels": {"role": "web", "zone": "a"}, "ready": False},
        {"name": "a", "labels": {"zone": "a", "role": "web"}, "ready": True},
    ]
    original = deepcopy((pods, selector))
    assert targets(pods, selector) == ["z", "a"]
    assert (pods, selector) == original


def test_missing_and_empty_value_are_different():
    pods = [
        {"name": "zero", "labels": {}, "ready": True},
        {"name": "empty", "labels": {"canary": ""}, "ready": True},
    ]
    assert targets(pods, {"canary": ""}) == ["empty"]


def test_empty_or_no_match():
    assert targets([], {"tier": "a"}) == []
    assert targets([{"name": "api", "labels": {"tier": "b"}, "ready": True}], {"tier": "a"}) == []
