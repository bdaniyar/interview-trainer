from sqlalchemy import ForeignKey, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship
from main import orders_with_user

class Base(DeclarativeBase): pass
class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    user: Mapped[User] = relationship()

def test_detached_scalar():
    engine = create_engine("sqlite://"); Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(Order(id=1, user=User(id=1))); session.commit()
        orders = session.scalars(orders_with_user(Order)).all()
        session.expunge_all()
        assert orders[0].user.id == 1


def test_one_query_for_more_than_one_order():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session, session.begin():
        owner = User(id=5)
        session.add_all([Order(id=6, user=owner), Order(id=3, user=owner)])
    calls = []
    with Session(engine) as reader:
        reader.connection().exec_driver_sql("PRAGMA reverse_unordered_selects = ON")
        event.listen(engine, "before_cursor_execute", lambda *args: calls.append(1))
        orders = reader.scalars(orders_with_user(Order)).all()
    assert [(order.id, order.user.id) for order in orders] == [(3, 5), (6, 5)]
    assert len(calls) == 1
