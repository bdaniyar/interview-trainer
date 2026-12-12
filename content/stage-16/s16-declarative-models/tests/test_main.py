import pytest
from sqlalchemy import Boolean, Integer, String, create_engine, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from main import Base, User

def test_schema():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    columns = inspect(engine).get_columns("users")
    assert {column["name"] for column in columns} == {"id", "email", "active"}
    assert User.__table__.c.email.unique is True and User.__table__.c.email.index is True


def test_types_default_and_explicit_false():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    columns = User.__table__.c
    assert columns.id.primary_key and isinstance(columns.id.type, Integer)
    assert isinstance(columns.email.type, String) and columns.email.type.length == 320
    assert isinstance(columns.active.type, Boolean) and columns.active.default is not None
    with Session(engine) as session:
        first = User(email="first@example.org")
        second = User(email="second@example.org", active=False)
        session.add_all([first, second])
        session.flush()
        assert first.active is True and second.active is False
        session.add(User(email=first.email))
        with pytest.raises(IntegrityError):
            session.flush()
