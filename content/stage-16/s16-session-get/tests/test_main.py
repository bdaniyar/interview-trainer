from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from main import get_or_none

class Base(DeclarativeBase): pass
class Item(Base):
    __tablename__ = "items"
    id: Mapped[int] = mapped_column(primary_key=True)

def test_get():
    engine = create_engine("sqlite://"); Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(Item(id=1)); session.commit()
        assert get_or_none(session, Item, 1).id == 1
        assert get_or_none(session, Item, 2) is None


def test_caller_can_cancel_pending_changes():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        item = Item(id=5)
        session.add(item)
        session.flush()
        assert get_or_none(session, Item, 5) is item
        assert get_or_none(session, Item, 9) is None
        session.rollback()
    with Session(engine) as reader:
        assert reader.get(Item, 5) is None
