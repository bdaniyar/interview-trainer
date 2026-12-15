import pytest
from main import parse_optional_int

@pytest.mark.parametrize(("value", "expected"), [(None, None), ("", None), ("42", 42), (-3, -3)])
def test_values(value, expected): assert parse_optional_int(value) == expected
@pytest.mark.parametrize("value", [True, "4.2", object()])
def test_invalid(value):
    with pytest.raises(ValueError): parse_optional_int(value)


def test_retains_conversion_cause():
    for value, cause in (("4.2", ValueError), (object(), TypeError)):
        with pytest.raises(ValueError, match="^invalid integer$") as caught:
            parse_optional_int(value)
        assert isinstance(caught.value.__cause__, cause)


def test_integer_zero_is_present():
    for value in (0, "0"):
        result = parse_optional_int(value)
        assert type(result) is int and result == 0


def test_false_is_not_missing():
    with pytest.raises(ValueError):
        parse_optional_int(False)
