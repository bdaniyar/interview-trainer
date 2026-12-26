from copy import deepcopy

from main import unreachable


def test_empty_no_owners_and_self_reference():
    assert unreachable({}, []) == set()
    links = {"job": ["job"], "empty": []}
    assert unreachable(links, []) == {"job", "empty"}
    assert unreachable(links, ["job"]) == {"empty"}


def test_directed_edges_reachable_and_unreachable_cycles():
    links = {
        "queue": ["a"], "a": ["b"], "b": ["a"],
        "x": ["y", "a"], "y": ["x"], "z": ["b"],
    }
    roots = ["queue", "queue", "z"]
    original = deepcopy(links)
    assert unreachable(links, roots) == {"x", "y"}
    assert roots == ["queue", "queue", "z"]
    assert links == original
    assert unreachable(links, ["x"]) == {"queue", "z"}


def test_long_chain():
    links = {str(i): [str(i + 1)] for i in range(3000)}
    links["3000"] = []
    assert unreachable(links, ["2"]) == {"0", "1"}
