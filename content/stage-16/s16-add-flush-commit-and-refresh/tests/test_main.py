from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from main import add_and_flush

class Base(DeclarativeBase): pass
class Item(Base):
    __tablename__ = "items"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

def test_flush_without_commit():
    engine = create_engine("sqlite://"); Base.metadata.create_all(engine)
    with Session(engine) as session:
        item = Item()
        assert add_and_flush(session, item) is item
        assert item.id is not None and session.in_transaction()
        item_id = item.id
        # Raw SQL avoids ORM autoflush hiding a missed flush().
        assert session.scalar(text("SELECT id FROM items")) == item_id
        session.rollback()
        assert session.get(Item, item_id) is None


def test_caller_can_commit_both_rows_together():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session, session.begin():
        first, second = Item(), Item()
        for item in (first, second):
            assert add_and_flush(session, item) is item
            assert item.id is not None
        ids = {first.id, second.id}
        assert len(ids) == 2

    with Session(engine) as reader:
        assert set(reader.scalars(text("SELECT id FROM items"))) == ids
