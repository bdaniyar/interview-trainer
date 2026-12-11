"""Keep deletion receipts outside the application database's backup timeline."""

from contextlib import closing, contextmanager
import os
from pathlib import Path
import sqlite3
from uuid import uuid4


LEDGER_PATH = Path(os.environ.get("P9_DELETION_LEDGER", "/var/lib/p9-retention/deletions.sqlite3"))


class LedgerUnavailable(RuntimeError):
    pass


def initialize(conn):
    """Bind a new or pre-ledger database; never replace an existing binding."""
    if conn.execute("SELECT ledger_id FROM p9_retention").fetchone():
        with open_bound(conn):
            return
    if conn.execute("SELECT current_database() AS name").fetchone()["name"] != "study":
        raise LedgerUnavailable("restore requires a snapshot already bound to its deletion ledger")
    with closing(sqlite3.connect(LEDGER_PATH)) as ledger, ledger:
        ledger.execute("CREATE TABLE IF NOT EXISTS authority (id INTEGER PRIMARY KEY CHECK (id = 1), ledger_id TEXT NOT NULL)")
        ledger.execute("INSERT OR IGNORE INTO authority VALUES (1, ?)", (str(uuid4()),))
        ledger.execute("CREATE TABLE IF NOT EXISTS deleted_jobs (job_id TEXT PRIMARY KEY)")
        ledger_id, = ledger.execute("SELECT ledger_id FROM authority WHERE id = 1").fetchone()
    conn.execute("INSERT INTO p9_retention (ledger_id) VALUES (%s)", (ledger_id,))


@contextmanager
def open_bound(conn):
    bound = conn.execute("SELECT ledger_id FROM p9_retention WHERE singleton").fetchone()
    # mode=rw refuses to create an empty authority after loss of the volume.
    try:
        ledger = sqlite3.connect(LEDGER_PATH.resolve().as_uri() + "?mode=rw", uri=True)
    except sqlite3.Error as exc:
        raise LedgerUnavailable("P9 deletion ledger unavailable") from exc
    with closing(ledger):
        identity = ledger.execute("SELECT ledger_id FROM authority WHERE id = 1").fetchone()
        if not bound or not identity or identity[0] != str(bound["ledger_id"]):
            raise LedgerUnavailable("P9 deletion ledger does not match the database")
        yield ledger


def record(conn, jobs):
    # Commit to the independent volume before the caller commits its DELETE.
    with open_bound(conn) as ledger, ledger:
        ledger.executemany("INSERT OR IGNORE INTO deleted_jobs VALUES (?)",
                           [(str(job["job_id"]),) for job in jobs])


def apply(conn):
    with open_bound(conn) as ledger:
        deleted = [row[0] for row in ledger.execute("SELECT job_id FROM deleted_jobs")]
    # Each ingested version is a fresh UUID, even when the owner reuses a document ID.
    return conn.execute("DELETE FROM p9_jobs WHERE job_id = ANY(%s::uuid[])", (deleted,)).rowcount
