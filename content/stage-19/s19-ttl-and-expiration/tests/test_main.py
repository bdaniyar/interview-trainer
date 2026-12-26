from unittest.mock import Mock

import pytest

from main import update_invite


class Store:
    def __init__(self):
        self.data = {"a": ("old", 19), "b": ("stay", 82)}
        self.calls = 0

    def set(self, key, value, *, xx=False, keepttl=False, ex=None):
        self.calls += 1
        assert xx, "Ключ может исчезнуть до записи"
        assert not (keepttl and ex is not None)
        if key not in self.data:
            return None
        self.data[key] = (value, self.data[key][1] if keepttl else ex)
        return True


def test_edit_does_not_restart_or_remove_timer():
    store = Store()
    assert update_invite(store, "a", "note", False) is True
    assert store.calls == 1
    assert store.data == {"a": ("note", 19), "b": ("stay", 82)}


def test_explicit_renewal_starts_new_window():
    store = Store()
    assert update_invite(store, "b", "new", True) is True
    assert store.calls == 1
    assert store.data == {"a": ("old", 19), "b": ("new", 300)}


def test_missing_invite_is_not_recreated():
    for renew in (False, True):
        store = Store()
        assert update_invite(store, "gone", "edited", renew) is False
        assert store.calls == 1
        assert store.data == {"a": ("old", 19), "b": ("stay", 82)}


def test_connection_failure_is_not_absence():
    client = Mock()
    client.set.side_effect = TimeoutError
    with pytest.raises(TimeoutError):
        update_invite(client, "a", "value", False)
    assert client.set.call_count == 1
