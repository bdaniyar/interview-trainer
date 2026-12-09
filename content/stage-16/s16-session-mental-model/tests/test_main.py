from unittest.mock import call, create_autospec

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from main import load_twice


class Base(DeclarativeBase):
    pass


class Item(Base):
    __tablename__ = "items"
    id: Mapped[int] = mapped_column(primary_key=True)


def test_identity():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(Item(id=1))
        session.commit()

        first, second = load_twice(session, Item, 1)
        assert first is not None
        assert first is second
        assert load_twice(session, Item, 2) == (None, None)


def test_reads_twice_without_managing_the_callers_session():
    session = create_autospec(Session, instance=True)
    first, second = object(), object()
    session.get.side_effect = [first, second]

    assert load_twice(session, Item, 7) == (first, second)
    session.get.assert_has_calls([call(Item, 7), call(Item, 7)])
    assert session.get.call_count == 2
    session.commit.assert_not_called()
    session.close.assert_not_called()
    session.rollback.assert_not_called()
