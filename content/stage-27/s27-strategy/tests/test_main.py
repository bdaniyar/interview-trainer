from unittest.mock import Mock

import pytest

from main import next_attempt


def test_forwards_attempt_once():
    strategy = Mock(return_value=11)
    assert next_attempt(7, 32, strategy) == 11
    strategy.assert_called_once_with(7)


def test_exhaustion_precedes_call():
    strategy = Mock(return_value=0)
    assert next_attempt(4, 0, strategy) is None
    strategy.assert_not_called()


def test_equal_or_longer_uses_up_all_time():
    for delay in (5, 6):
        strategy = Mock(return_value=delay)
        assert next_attempt(2, 5, strategy) is None
        strategy.assert_called_once_with(2)


def test_immediate_and_cancelled():
    assert next_attempt(1, 1, lambda n: 0) == 0
    assert next_attempt(2, 8, lambda n: None) is None


def test_failure_is_not_a_delay():
    strategy = Mock(side_effect=LookupError)
    with pytest.raises(LookupError):
        next_attempt(3, 4, strategy)
    strategy.assert_called_once_with(3)
