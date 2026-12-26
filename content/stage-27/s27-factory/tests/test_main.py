from unittest.mock import Mock, call

import pytest

from main import make_sender


def test_only_the_requested_builder_runs():
    first, second = object(), object()
    selected = Mock(side_effect=[first, second])
    other = Mock()
    builders = {"fallback": other, "push": selected}
    assert make_sender("push", builders, 8) is first
    assert make_sender("push", builders, 1) is second
    assert selected.call_args_list == [call(8), call(1)]
    other.assert_not_called()
    assert builders == {"fallback": other, "push": selected}


def test_unknown_channel_has_no_side_effects():
    build = Mock()
    with pytest.raises(ValueError):
        make_sender("EMAIL", {"email": build}, 5)
    build.assert_not_called()
    with pytest.raises(ValueError):
        make_sender("mail", {}, 2)


def test_key_error_from_builder_survives():
    failure = KeyError("api-setting")
    with pytest.raises(KeyError) as raised:
        make_sender("push", {"push": Mock(side_effect=failure)}, 3)
    assert raised.value is failure


def test_other_errors_survive():
    failure = RuntimeError("offline")
    with pytest.raises(RuntimeError) as raised:
        make_sender("offline", {"offline": Mock(side_effect=failure)}, 2)
    assert raised.value is failure
