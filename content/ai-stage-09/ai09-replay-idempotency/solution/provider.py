"""Local fake provider: receipt and synthetic effect live in one SQLite row."""

from contextlib import closing
from pathlib import Path
import sqlite3


class NotSent(Exception):
    """The provider did not accept the call."""


class OutcomeUnknown(Exception):
    """The caller did not get a receipt; the provider may have acted."""


class KeyConflict(Exception):
    """A stable key was reused for a different payload."""


class LocalProvider:
    def __init__(self, path: Path, *, deduplicates: bool, failures=()):
        self.path = path
        self.deduplicates = deduplicates
        self.failures = iter(failures)
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS effects (
                receipt INTEGER PRIMARY KEY, stable_key TEXT UNIQUE, payload TEXT NOT NULL
            )""")

    def __call__(self, key: str, payload: str) -> int:
        phase = next(self.failures, None)
        if phase == "before":
            raise NotSent
        database_key = key if self.deduplicates else None
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            previous = db.execute(
                "SELECT receipt, payload FROM effects WHERE stable_key = ?", (database_key,)
            ).fetchone()
            if previous is None:
                receipt = db.execute(
                    "INSERT INTO effects (stable_key, payload) VALUES (?, ?)", (database_key, payload)
                ).lastrowid
            elif previous[1] != payload:
                raise KeyConflict
            else:
                receipt = previous[0]
        if phase == "after":
            raise OutcomeUnknown
        return receipt

    def count(self) -> int:
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("SELECT COUNT(*) FROM effects").fetchone()[0]
