import pytest
from pydantic import ValidationError

from main import Address, UserProfile


def test_nested_model_and_independent_defaults():
    first = UserProfile(id=1, address={"city": "Almaty", "country_code": "KZ"})
    second = UserProfile(id=2, address=Address(city="Astana", country_code="KZ"))

    first.tags.append("python")

    assert isinstance(first.address, Address)
    assert first.address.city == "Almaty"
    assert first.model_dump()["address"] == {"city": "Almaty", "country_code": "KZ"}
    assert second.tags == []


def test_supplied_tags_are_kept():
    profile = UserProfile(id=1, address={"city": "Almaty", "country_code": "KZ"}, tags=["backend"])

    assert profile.tags == ["backend"]


@pytest.mark.parametrize("overrides", [
    {"id": 0},
    {"address": {"city": "Almaty", "country_code": "K"}},
    {"address": {"city": "Almaty", "country_code": "KAZ"}},
    {"address": {"country_code": "KZ"}},
])
def test_invalid_profile(overrides):
    data = {"id": 1, "address": {"city": "Almaty", "country_code": "KZ"}}
    data.update(overrides)

    with pytest.raises(ValidationError):
        UserProfile(**data)
