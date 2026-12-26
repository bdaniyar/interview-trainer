import pytest

from main import update_profile


def test_replacement_omits_old_fields():
    current = {"name": "Лея", "city": "Тараз", "notify": True}
    document = {"name": "Майя", "notify": False}
    assert update_profile(current, "PUT", document) == {"name": "Майя", "notify": False}


def test_patch_preserves_absent_fields_and_false():
    current = {"name": "Алан", "city": "Актау", "notify": True}
    assert update_profile(current, "PATCH", {"notify": False}) == {
        "name": "Алан", "city": "Актау", "notify": False,
    }
    assert update_profile({"name": "Алан"}, "PATCH", {"city": "Актау", "notify": True}) == current


def test_removal_can_repeat():
    current = {"name": "Дамир", "city": "Семей"}
    patch = {"city": None, "notify": None}
    once = update_profile(current, "PATCH", patch)
    assert once == {"name": "Дамир"}
    assert update_profile(once, "PATCH", patch) == once


def test_invalid_documents_do_not_change_profile():
    for method, body in [
        ("PUT", {"city": "Актау"}),
        ("PUT", {"name": "А", "city": None}),
        ("PUT", {"name": None}),
        ("PATCH", {"city": "Астана", "name": None}),
        ("POST", {"name": "Инга"}),
    ]:
        current = {"name": "Жан"}
        original = body.copy()
        with pytest.raises(ValueError):
            update_profile(current, method, body)
        assert current == {"name": "Жан"} and body == original


def test_independent_result_and_unchanged_inputs():
    for method, body in [("PUT", {"name": "Нур"}), ("PATCH", {}), ("PATCH", {"city": "Тараз"})]:
        current = {"name": "Ира"}
        original = body.copy()
        result = update_profile(current, method, body)
        assert isinstance(result, dict)
        assert result is not body and result is not current
        assert result["name"] == body.get("name", "Ира")
        assert current == {"name": "Ира"} and body == original
