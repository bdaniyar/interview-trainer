import pytest


def shipping_cost(subtotal: int) -> int:
    return 0 if subtotal >= 1000 else 150


@pytest.mark.parametrize(
    ("subtotal", "expected"),
    [
        pytest.param(200, 150, id="regular-order"),
        pytest.param(999, 150, id="below-threshold"),
        pytest.param(1000, 0, id="at-threshold"),
    ],
)
def test_shipping_cost(subtotal, expected):
    assert shipping_cost(subtotal) == expected


if __name__ == "__main__":
    raise SystemExit(pytest.main(["-q", "-p", "no:cacheprovider", __file__]))
