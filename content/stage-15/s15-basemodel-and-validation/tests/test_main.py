import pytest
from pydantic import ValidationError

from main import UserCreate


@pytest.mark.parametrize("username, age", [("aida", 18), ("ali", 14), ("ali", 120)])
def test_valid(username, age):
    assert UserCreate(username=username, age=age).model_dump() == {
        "username": username,
        "age": age,
    }


@pytest.mark.parametrize(
    "data",
    [
        {"username": "ab", "age": 18},
        {"username": "aida", "age": 13},
        {"username": "aida", "age": 121},
        {"username": "aida", "age": None},
        {"username": "aida"},
        {"age": 18},
    ],
)
def test_invalid(data):
    with pytest.raises(ValidationError):
        UserCreate(**data)
