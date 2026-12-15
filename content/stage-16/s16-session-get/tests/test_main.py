import re

import pytest
from sqlalchemy import TextClause, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from main import get_or_none


class Base(DeclarativeBase):
    pass


class Item(Base):
    __tablename__ = "items"
    id: Mapped[int] = mapped_column(primary_key=True)


@pytest.fixture
def engine():
    return create_engine("sqlite://")


@pytest.fixture(autouse=True)
def tables(engine):
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)
    engine.dispose()


def is_read(cursor, sql, context):
    if cursor.description is None:
        return False
    query = getattr(context.compiled, "statement", None)
    # FromStatement itself has is_select=False even for SELECT. Classify
    # its inner statement, letting textual SQL reach the driver checks below.
    if getattr(query, "is_from_statement", False):
        query = query.element
    if query is not None and not isinstance(query, TextClause):
        return getattr(query, "is_select", False)

    # text() and exec_driver_sql() have no typed statement. PostgreSQL reports
    # the outer command even for WITH. SQLite also returns rows for PRAGMA
    # and for INSERT / UPDATE / DELETE with RETURNING.
    if getattr(cursor, "statusmessage", None):
        return cursor.statusmessage.startswith("SELECT ")
    comments_and_literals = r"--[^\n]*|/\*.*?\*/|'(?:''|[^'])*'|\"(?:\"\"|[^\"])*\""
    sql = re.sub(comments_and_literals, " ", sql, flags=re.S).lstrip().upper()
    if re.match(r"WITH\b", sql):
        return not re.search(r"\)\s*(INSERT|UPDATE|DELETE|REPLACE)\b", sql)
    return bool(re.match(r"SELECT\b", sql))


def capture_reads(engine):
    reads = []

    @event.listens_for(engine, "after_cursor_execute")
    def capture(conn, cursor, statement, parameters, context, executemany):
        if is_read(cursor, statement, context):
            reads.append((statement, parameters))

    return reads


def test_get(engine):
    with Session(engine) as session:
        session.add(Item(id=1))
        session.commit()
        assert get_or_none(session, Item, 1).id == 1
        assert get_or_none(session, Item, 2) is None


def test_caller_can_cancel_pending_changes(engine):
    with Session(engine) as session:
        item = Item(id=5)
        session.add(item)
        session.flush()
        assert get_or_none(session, Item, 5) is item
        assert get_or_none(session, Item, 9) is None
        session.rollback()
    with Session(engine) as reader:
        assert reader.get(Item, 5) is None


def test_cached_item_reloads_only_after_expiration(engine):
    with Session(engine) as writer, writer.begin():
        writer.add(Item(id=23))

    reads = capture_reads(engine)
    with Session(engine) as reader:
        item = get_or_none(reader, Item, 23)
        assert item.id == 23
        assert len(reads) == 1, "Для первого чтения достаточно одного SELECT"
        assert get_or_none(reader, Item, 23) is item
        assert len(reads) == 1, "Повторное чтение загруженного объекта сделало лишний SELECT"
        reader.expire(item)
        assert get_or_none(reader, Item, 23) is item
        assert len(reads) == 2, "После expire объект нужно обновить одним SELECT"


def test_missing_item_needs_one_read(engine):
    reads = capture_reads(engine)
    with Session(engine) as reader:
        assert get_or_none(reader, Item, 99) is None
        assert len(reads) == 1, "Если записи нет, достаточно одного SELECT"
