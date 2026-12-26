from unittest.mock import Mock

import pytest

from main import on_note


def test_rights_are_scoped_to_the_note():
    roles = {"red": "reader", "blue": "editor"}
    perform = Mock()
    assert on_note(roles, "red", "note:edit", perform) is False
    assert on_note(roles, "green", "note:read", perform) is False
    perform.assert_not_called()
    assert roles == {"red": "reader", "blue": "editor"}


def test_unknown_team_denies_even_when_keys_match():
    perform = Mock()
    for invalid in (None, ""):
        assert on_note({invalid: "editor"}, invalid, "note:edit", perform) is False
    perform.assert_not_called()


def test_exact_roles_and_actions_only():
    perform = Mock()
    for role, action in [("guest", "note:read"), ("Editor", "note:edit"),
                         ("editor", "note:delete"), ("editor", "note:read-all")]:
        assert on_note({"org": role}, "org", action, perform) is False
    perform.assert_not_called()


def test_allowed_operation_runs_once_even_when_result_is_falsy():
    for role, action in [("reader", "note:read"), ("editor", "note:edit"), ("editor", "note:read")]:
        roles = {"a": role}
        perform = Mock(return_value=False)
        assert on_note(roles, "a", action, perform) is True
        perform.assert_called_once_with()
        assert roles == {"a": role}


def test_revocation_takes_effect_on_next_request():
    roles = {"work": "editor"}
    perform = Mock()
    assert on_note(roles, "work", "note:edit", perform) is True
    roles["work"] = "reader"
    assert on_note(roles, "work", "note:edit", perform) is False
    perform.assert_called_once_with()


def test_failure_is_not_permission_denied():
    failure = KeyError("unavailable")
    perform = Mock(side_effect=failure)
    with pytest.raises(KeyError) as error:
        on_note({"a": "reader"}, "a", "note:read", perform)
    assert error.value is failure
    perform.assert_called_once_with()
