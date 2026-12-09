import pytest
from pydantic import ValidationError

from main import UserPatch


@pytest.mark.parametrize("data, expected", [
    ({}, {}),
    ({"display_name": None}, {"display_name": None}),
    ({"age": None}, {"age": None}),
    ({"display_name": "Aida"}, {"display_name": "Aida"}),
    ({"age": 0}, {"age": 0}),
    ({"display_name": None, "age": 28}, {"display_name": None, "age": 28}),
])
def test_representation_preserves_supplied_fields(data, expected):
    assert UserPatch(**data).model_dump(exclude_unset=True) == expected


@pytest.mark.parametrize("data", [
    {"role": "admin"},
    {"age": "unknown"},
])
def test_invalid(data):
    with pytest.raises(ValidationError):
        UserPatch(**data)
