"""Lesson 17.2. Migrate a disposable booking database, including pre-existing data."""
from pathlib import Path
from tempfile import TemporaryDirectory

import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from alembic.migration import MigrationContext


def migrate(engine, operation, target):
    config = Config()
    config.set_main_option("script_location", str(Path(__file__).resolve().parent))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        operation(config, target)


def check(engine, revision, columns, expected):
    with engine.connect() as reader:
        current = MigrationContext.configure(reader).get_current_revision()
        names = [c["name"] for c in sa.inspect(reader).get_columns("bookings")]
        rows = reader.execute(sa.text("SELECT * FROM bookings ORDER BY id"))
        data = [tuple(row) for row in rows]
    print(current, names, data)
    if (current, names, data) != (revision, columns, expected):
        raise AssertionError(f"Expected {revision}, {columns}, {expected}")


def exercise(engine):
    migrate(engine, command.upgrade, "bookings")
    with engine.begin() as connection:
        connection.execute(sa.text("INSERT INTO bookings (id, room) VALUES (1, 207)"))
    check(engine, "bookings", ["id", "room"], [(1, 207)])

    migrate(engine, command.upgrade, "head")
    check(engine, "note", ["id", "room", "note"], [(1, 207, None)])
    with engine.begin() as connection:
        connection.execute(sa.text("UPDATE bookings SET note = 'late' WHERE id = 1"))
    check(engine, "note", ["id", "room", "note"], [(1, 207, "late")])

    migrate(engine, command.downgrade, "bookings")
    check(engine, "bookings", ["id", "room"], [(1, 207)])
    migrate(engine, command.upgrade, "head")
    check(engine, "note", ["id", "room", "note"], [(1, 207, None)])


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        database = Path(directory) / "booking.db"
        engine = sa.create_engine(sa.URL.create("sqlite", database=str(database)))
        try:
            exercise(engine)
        finally:
            engine.dispose()
