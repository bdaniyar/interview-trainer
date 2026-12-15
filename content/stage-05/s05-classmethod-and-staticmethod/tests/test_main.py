from inspect import getattr_static

import pytest
from main import User

def test_subclass_and_normalization():
    class Admin(User): pass
    value = Admin.from_mapping({"id": 7, "email": " A@Example.COM "})
    assert isinstance(value, Admin) and (value.user_id, value.email) == (7, "a@example.com")
def test_invalid():
    with pytest.raises(ValueError): User.from_mapping({"id": 0, "email": "a@x.io"})


def test_negative_id_and_blank_email():
    for user_id, email in [(-1, "a@x.io"), (1, "   ")]:
        with pytest.raises(ValueError):
            User.from_mapping({"id": user_id, "email": email})


def test_normalization_through_instance():
    user = User.from_mapping({"id": 2, "email": "b@x"})
    assert user.normalize_email(" A@X ") == "a@x"


def test_normalizer_is_static():
    # Both classmethod and staticmethod work via the class and an instance.
    # Inspect the declared descriptor before Python binds it to a class.
    assert isinstance(getattr_static(User, "normalize_email"), staticmethod), (
        "normalize_email должна быть статическим методом без привязки к классу"
    )
