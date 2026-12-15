import inspect
import pytest
from main import build_page_query

def test_contract():
    assert build_page_query("users", limit=10, offset=5) == {"resource": "users", "limit": 10, "offset": 5}
def test_signature():
    kinds = [p.kind for p in inspect.signature(build_page_query).parameters.values()]
    assert kinds == [inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.KEYWORD_ONLY, inspect.Parameter.KEYWORD_ONLY]
def test_invalid():
    with pytest.raises(ValueError): build_page_query("users", limit=0)


def test_default_page():
    assert build_page_query("users") == {"resource": "users", "limit": 20, "offset": 0}


def test_other_resources_and_inclusive_limits():
    assert build_page_query("events", limit=100) == {"resource": "events", "limit": 100, "offset": 0}
    assert build_page_query("notes", limit=1, offset=2) == {"resource": "notes", "limit": 1, "offset": 2}


def test_invalid_page_boundaries():
    for name, options in [
        ("events", {"limit": -1}),
        ("events", {"limit": 0.5}),
        ("events", {"limit": 101}),
        ("events", {"offset": -1}),
        ("", {}),
    ]:
        with pytest.raises(ValueError):
            build_page_query(name, **options)
