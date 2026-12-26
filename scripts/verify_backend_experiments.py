"""Regenerate or check the frontend traces against real local services.

Run only with the disposable loopback database in docs/experiments/backend.md.
"""

import argparse
from itertools import product
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

from fastapi.testclient import TestClient
import psycopg
from sqlalchemy import URL, create_engine, event, inspect, select, text
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
import sqlalchemy

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "frontend/tests/backendExperiments.json"
SHOP = ROOT / "sql_runner/resources/shop-v1"
QUEUE = ROOT / "projects/durable_queue"
sys.path.insert(0, str(ROOT))

from projects.durable_queue.queue_app.api import create_app
from projects.durable_queue.queue_app.worker import process


def connect(url):
    return psycopg.connect(url.set(drivername="postgresql").render_as_string())


def namespace(cluster):
    # Each scenario starts with fresh tables, including fresh primary-key sequences.
    name = "experiment_" + uuid4().hex
    with connect(cluster) as db:
        db.execute(f"CREATE SCHEMA {name}")
    return cluster.update_query_dict({"options": f"-csearch_path={name}"})


def shop_results(cluster):
    url = namespace(cluster)
    with connect(url) as db:
        db.execute((SHOP / "schema.sql").read_text())
        db.execute((SHOP / "seed.sql").read_text())
        for extra in (False, True):
            if extra:
                db.execute("INSERT INTO users (id,email,created_at) VALUES (5,'e@example.com','2026-03-01')")
            for status, placement in product(("paid", "new", "cancelled"), ("on", "where", "or")):
                clause = "AND" if placement == "on" else "WHERE"
                clause += f" o.status = '{status}'"
                if placement == "or":
                    clause += " OR o.id IS NULL"
                rows = db.execute(
                    "SELECT u.id, o.id, o.status FROM users u "
                    f"LEFT JOIN orders o ON o.user_id = u.id {clause} ORDER BY u.id, o.id"
                ).fetchall()
                yield dict(input=dict(placement=placement, status=status, extra=extra),
                           clause=clause, rows=rows)


class Base(DeclarativeBase):
    pass


class Booking(Base):
    __tablename__ = "bookings"
    id: Mapped[int] = mapped_column(primary_key=True)
    room: Mapped[int]


def booking_trace(url, after_add, finish):
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    frames = []
    try:
        # Reserve A's connection throughout, so a read via B never reuses it.
        with engine.connect() as conn, Session(conn) as writer:
            if conn.dialect.name == "postgresql":
                assert conn.get_isolation_level() == "READ COMMITTED"
            statements = []
            event.listen(conn, "before_cursor_execute",
                         lambda _, __, sql, *args: statements.append(sql.split()[0]))
            event.listen(conn, "commit", lambda _: statements.append("COMMIT"))
            event.listen(conn, "rollback", lambda _: statements.append("ROLLBACK"))
            booking = Booking(room=301)

            def record(action):
                observed = statements.copy()
                state = inspect(booking)
                status = ("expired" if state.expired else "transient" if state.transient
                          else "pending" if state.pending else "persistent")
                # Inspect loaded values directly. A normal attribute read after
                # commit would itself issue SELECT and change the observed state.
                with Session(engine) as reader:
                    room = reader.scalars(select(Booking.room)).one_or_none()
                # Never open a database transaction just to inspect pending add.
                if action in {"commit", "rollback"}:
                    row = room
                elif action == "add":
                    row = None
                else:
                    row = conn.exec_driver_sql("SELECT room FROM bookings").scalar_one()
                statements.clear()  # exclude our diagnostic SELECT
                frames.append(dict(action=action, sql=observed, state=status,
                                   id=state.dict.get("id"), room=state.dict.get("room"),
                                   row=row, reader=room))

            writer.add(booking)
            record("add")
            if after_add != "none":
                writer.flush()
                record("flush")
                if after_add in {"update", "refresh"}:
                    writer.execute(text("UPDATE bookings SET room = 302 WHERE id = :id"), {"id": booking.id})
                    record("UPDATE")
                    if after_add == "refresh":
                        writer.refresh(booking)
                        record("refresh")
            if finish == "commit":
                writer.commit()
            else:
                writer.rollback()
            record(finish)
        if engine.dialect.name == "postgresql" and finish == "rollback":
            with engine.begin() as probe:
                next_id = probe.exec_driver_sql("INSERT INTO bookings(room) VALUES (303) RETURNING id")
                assert next_id.scalar_one() == (1 if after_add == "none" else 2)
    finally:
        engine.dispose()
    return frames


def booking_results(cluster):
    for after_add, finish in product(("none", "flush", "update", "refresh"), ("commit", "rollback")):
        frames = booking_trace(namespace(cluster), after_add, finish)
        with TemporaryDirectory() as tmp:
            sqlite = URL.create("sqlite", database=str(Path(tmp) / "rooms.db"))
            assert booking_trace(sqlite, after_add, finish) == frames
        yield dict(input=dict(afterAdd=after_add, finish=finish), frames=frames)


def retry_trace(url, key, n, lost):
    # Use only the project tables. Role and database permissions are out of scope.
    ddl = (QUEUE / "schema.sql").read_text()
    with connect(url) as db:
        db.execute(ddl[ddl.index("CREATE TABLE jobs"):ddl.index("GRANT USAGE")])
    app = create_app(url)
    store = app.state.store
    try:
        with TestClient(app) as client:
            attempts = []
            ids = []
            for index, (header, size) in enumerate((("k4", 4), (key, n))):
                response = client.post("/jobs", headers={"Idempotency-Key": header},
                                       json={"payload": {"n": size}})
                status = response.status_code
                assert status in {200, 201, 409}
                job = response.json().get("id")
                if status == 201:
                    ids.append(job)
                # Suppress the first response for the simulated client only.
                # No field of the second request depends on that response.
                attempts.append(dict(status=status, client=None if lost and index == 0 else status,
                                     job=ids.index(job) + 1 if job else None))
            for _ in ids:
                process(store, store.claim("lab"))
            with store.engine.connect() as db:
                jobs = sorted((dict(id=ids.index(str(job)) + 1, key=name.removeprefix("api:"), n=payload["n"])
                               for job, name, payload in db.execute(text("SELECT id,idempotency_key,payload FROM jobs"))),
                              key=lambda r: r["id"])
                effects = sorted((dict(id=ids.index(str(job)) + 1, sum=value["sum_squares"])
                                  for job, value in db.execute(text("SELECT job_id,value FROM effects"))),
                                 key=lambda r: r["id"])
            assert len(jobs) == len(effects) == len(ids)
            return dict(attempts=attempts, jobs=jobs, effects=effects)
    finally:
        store.engine.dispose()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--write", action="store_true", help="Regenerate the Vitest fixture after review")
    args = parser.parse_args()
    if not __debug__ or not 1024 <= args.port <= 65535:
        parser.error("Use Python without -O and a disposable high port")
    url = URL.create("postgresql+psycopg", username="postgres", host="127.0.0.1",
                     port=args.port, database="pythoria_experiments", query={"connect_timeout": "4"})
    with connect(url) as db:
        version = db.execute("SHOW server_version").fetchone()[0]
        print(f"PostgreSQL {version}, SQLAlchemy {sqlalchemy.__version__}, Python {sys.version.split()[0]}")
    data = {
        "join": list(shop_results(url)),
        "booking": list(booking_results(url)),
        "retry": [dict(input=dict(key=key, n=n, lost=lost), result=retry_trace(namespace(url), key, n, lost))
                  for key, n, lost in product(("k4", "k5"), (4, 5), (False, True))],
    }
    if args.write:
        # One scenario per line keeps generated traces easy to diff.
        groups = [f'  "{group}": [\n' + ",\n".join("    " + json.dumps(item) for item in items) + "\n  ]"
                  for group, items in data.items()]
        FIXTURE.write_text("{\n" + ",\n".join(groups) + "\n}\n")
    assert json.loads(FIXTURE.read_text()) == json.loads(json.dumps(data)), "Trace differs from Vitest fixture"
    print("Verified", {group: len(rows) for group, rows in data.items()})


if __name__ == "__main__":
    main()
