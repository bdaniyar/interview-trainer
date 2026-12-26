from unittest.mock import Mock

import pytest

from main import read_report


def test_challenge_when_credentials_absent():
    load = Mock()
    assert read_report(None, load) == (401, "Bearer", None)
    load.assert_not_called()


def test_empty_scopes_after_authentication():
    load = Mock()
    assert read_report(set(), load) == (403, 'Bearer error="insufficient_scope"', None)
    load.assert_not_called()


def test_exact_scope_required_before_read():
    scopes = {"reports:write", "reports:read_all", "REPORTS:READ"}
    load = Mock()
    assert read_report(scopes, load) == (403, 'Bearer error="insufficient_scope"', None)
    load.assert_not_called()
    assert scopes == {"reports:write", "reports:read_all", "REPORTS:READ"}


def test_read_once_with_extra_permissions():
    scopes = {"reports:read", "other"}
    for data in [{}, {"total": 52}]:
        load = Mock(return_value=data)
        assert read_report(scopes, load) == (200, None, data)
        load.assert_called_once_with()
        assert scopes == {"reports:read", "other"}


def test_loading_failure_is_not_an_authorization_decision():
    load = Mock(side_effect=TimeoutError)
    with pytest.raises(TimeoutError):
        read_report({"reports:read"}, load)
    load.assert_called_once_with()
