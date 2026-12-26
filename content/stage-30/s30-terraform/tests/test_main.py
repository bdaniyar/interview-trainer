from copy import deepcopy

from main import deletions


def test_direct_and_both_replacement_orders():
    plan = {"resource_changes": [
        {"address": "data.z", "change": {"actions": ["create", "delete"]}},
        {"address": "data.b", "change": {"actions": ["update"]}},
        {"address": "data.a", "change": {"actions": ["delete"]}},
        {"address": "module.logs.data.a", "change": {"actions": ["delete", "create"]}},
    ]}
    before = deepcopy(plan)
    assert deletions(plan) == ["data.z", "data.a", "module.logs.data.a"]
    assert plan == before


def test_absent_or_empty():
    assert deletions({}) == []
    assert deletions({"resource_changes": []}) == []


def test_only_the_action_matters():
    plan = {"resource_changes": [
        {"address": "data.delete", "change": {"actions": ["no-op"]}},
        {"address": "data.x", "change": {"actions": ["create"], "after": {"label": "delete"}}},
        {"address": "data.y", "change": {"actions": ["read"]}},
    ]}
    assert deletions(plan) == []
