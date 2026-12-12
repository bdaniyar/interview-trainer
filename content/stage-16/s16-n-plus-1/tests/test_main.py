from sqlalchemy import ForeignKey, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship
from main import users_with_roles

class Base(DeclarativeBase): pass
class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    roles: Mapped[list["Role"]] = relationship()
class Role(Base):
    __tablename__ = "roles"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))

def test_two_queries():
    engine = create_engine("sqlite://"); Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all([User(id=1, roles=[Role(id=1)]), User(id=2, roles=[Role(id=2)])])
        session.commit()
        calls = []
        event.listen(engine, "before_cursor_execute", lambda *args: calls.append(1))
        users = session.scalars(users_with_roles(User)).all()
        assert [len(user.roles) for user in users] == [1, 1]
        assert len(calls) == 2


def test_roles_with_an_empty_collection_in_fresh_session():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session, session.begin():
        session.add_all([User(id=9), User(id=4, roles=[Role(id=7), Role(id=8)]), User(id=2)])
    calls = []
    with Session(engine) as reader:
        reader.connection().exec_driver_sql("PRAGMA reverse_unordered_selects = ON")
        event.listen(engine, "before_cursor_execute", lambda *args: calls.append(1))
        users = reader.scalars(users_with_roles(User)).all()
        assert [(u.id, sorted(r.id for r in u.roles)) for u in users] == [
            (2, []), (4, [7, 8]), (9, [])
        ]
        assert len(calls) == 2
