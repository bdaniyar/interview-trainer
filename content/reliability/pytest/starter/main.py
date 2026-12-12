import pytest


def total(units: int) -> int:
    if units < 1:
        raise ValueError("units must be positive")
    return units * 120


def test_two_units_cost_240():
    assert total(2) == 240


def test_rejects_zero_units():
    with pytest.raises(ValueError, match="must be positive"):
        total(0)


if __name__ == "__main__":
    # Run запускает Python. Укажем pytest файл, в котором лежат тесты.
    raise SystemExit(pytest.main(["-q", "-p", "no:cacheprovider", __file__]))
