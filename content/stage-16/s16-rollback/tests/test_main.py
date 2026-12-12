import pytest
from unittest.mock import create_autospec
from sqlalchemy import String, create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from main import persist

class Base(DeclarativeBase): pass
class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String, unique=True)

def test_rollback_keeps_session_usable():
    engine = create_engine("sqlite://"); Base.metadata.create_all(engine)
    with Session(engine) as session:
        persist(session, User(id=1, email="a"))
        with pytest.raises(IntegrityError): persist(session, User(id=2, email="a"))
        assert session.scalar(select(User).where(User.id == 1)).email == "a"


def test_success_is_visible_in_another_session():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        user = User(id=7, email="other")
        assert persist(session, user) is user
    with Session(engine) as reader:
        assert reader.get(User, 7).email == "other"


def test_failed_commit_propagates_original_error():
    session = create_autospec(Session, instance=True)
    error = ValueError("commit failed")
    session.commit.side_effect = error
    with pytest.raises(ValueError) as captured:
        persist(session, User(id=2, email="ok"))
    assert captured.value is error
    session.rollback.assert_called_once_with()
