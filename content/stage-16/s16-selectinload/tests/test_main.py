import re
from collections.abc import Mapping

import pytest
from sqlalchemy import ForeignKey, TextClause, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship

from main import projects_with_tasks


class Base(DeclarativeBase):
    pass


class Project(Base):
    __tablename__ = "projects"
    id: Mapped[int] = mapped_column(primary_key=True)
    tasks: Mapped[list["TaskModel"]] = relationship()


class TaskModel(Base):
    __tablename__ = "tasks"
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))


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


def test_detached_collection(engine):
    with Session(engine) as session:
        session.add(Project(id=1, tasks=[TaskModel(id=1), TaskModel(id=2)]))
        session.commit()
        projects = session.scalars(projects_with_tasks(Project)).all()
        session.expunge_all()
        assert [task.id for task in projects[0].tasks] == [1, 2]


def test_empty_project_survives_and_tasks_are_ready_after_close(engine):
    with Session(engine) as session, session.begin():
        session.add_all([Project(id=9), Project(id=6, tasks=[TaskModel(id=7)])])
    with Session(engine) as reader:
        if engine.dialect.name == "sqlite":
            reader.connection().exec_driver_sql("PRAGMA reverse_unordered_selects = ON")
        reads = capture_reads(engine)
        projects = reader.scalars(projects_with_tasks(Project)).all()
    assert [(p.id, [t.id for t in p.tasks]) for p in projects] == [(6, [7]), (9, [])]
    assert len(reads) == 2


def test_child_select_uses_parent_keys(engine):
    with Session(engine) as writer, writer.begin():
        writer.add_all([Project(id=6, tasks=[TaskModel(id=7)]), Project(id=9)])

    reads = capture_reads(engine)
    with Session(engine) as reader:
        projects = reader.scalars(projects_with_tasks(Project)).all()
    assert [p.id for p in projects] == [6, 9]
    assert len(reads) == 2
    sql, parameters = reads[1]
    assert re.search(r'\bproject_id\s+IN\s*\(', sql.replace('"', ''), re.I), (
        "Проверь, как второй SELECT выбирает задачи по ключам проектов"
    )
    keys = parameters.values() if isinstance(parameters, Mapping) else parameters
    assert sorted(keys) == [6, 9], "Нужны ключи обоих проектов, включая пустой"
