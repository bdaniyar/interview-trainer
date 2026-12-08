"""Trusted operator boundary for S Y N T H E T I C bookings only.

The model/stdio server never imports this capability; the host's local operator
must explicitly approve. One SQLite transaction commits booking and effect.
"""
from __future__ import annotations

import json
import sqlite3
import time
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from projects.booking_assistant.contracts import Principal
from projects.multi_tool_assistant.workflow import Pending


APPLICATION_ID = 0x50543737
SCHEMA = """
CREATE TABLE IF NOT EXISTS lab_bookings(
 tenant TEXT, booking_id INTEGER, owner TEXT NOT NULL, version INTEGER NOT NULL,
 state TEXT NOT NULL, revoked INTEGER NOT NULL, PRIMARY KEY(tenant,booking_id));
CREATE TABLE IF NOT EXISTS lab_proposals(
 id TEXT PRIMARY KEY, tenant TEXT NOT NULL, subject TEXT NOT NULL, args TEXT NOT NULL,
 action TEXT NOT NULL, version INTEGER NOT NULL, expires REAL NOT NULL,
 approval TEXT NOT NULL DEFAULT 'pending');
CREATE TABLE IF NOT EXISTS lab_effects(
 proposal_id TEXT PRIMARY KEY REFERENCES lab_proposals(id),
 action TEXT NOT NULL, tenant TEXT NOT NULL, booking_id INTEGER NOT NULL, version INTEGER NOT NULL,
 UNIQUE(tenant, booking_id, version));
"""


class NotPermitted(ValueError):
    pass


class UnknownOutcome(TimeoutError):
    pass


@dataclass(frozen=True)
class Effect:
    proposal_id: str
    booking_id: int
    version: int


def arguments(booking_id):
    if type(booking_id) is not int or not 0 < booking_id <= 2147483647:
        raise NotPermitted("invalid argument")
    return json.dumps({"booking_id":booking_id}, sort_keys=True, separators=(",", ":"))


class ApprovalStore:
    def __init__(self, path: Path, *, clock=time.time, create: bool = False):
        self.path = Path(path).resolve()
        self.clock = clock
        if create:
            # Exclusive creation prevents overwriting a learner or existing database.
            with self.path.open("xb"):
                pass
            try:
                with self._db() as db:
                    db.executescript(f"PRAGMA application_id = {APPLICATION_ID};\n" + SCHEMA)
            except Exception:
                self.path.unlink(missing_ok=True)
                raise
        with self._db() as db:
            if db.execute("PRAGMA application_id").fetchone()[0] != APPLICATION_ID:
                raise NotPermitted("not a P7 laboratory database")

    @contextmanager
    def _db(self):
        with closing(sqlite3.connect(self.path.as_uri() + "?mode=rw", uri=True, timeout=3,
                                     isolation_level=None)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys = ON")
            yield db

    @contextmanager
    def _transaction(self):
        with self._db() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                yield db
                db.commit()
            except BaseException:
                db.rollback()
                raise

    def seed(self, actor: Principal, booking_id: int):
        """Explicit fixture setup, not a tool or mutation of P3's store."""
        arguments(booking_id)
        with self._transaction() as db:
            db.execute("INSERT INTO lab_bookings VALUES(?,?,?,1,'confirmed',0)",
                       (actor.tenant, booking_id, actor.subject))

    @staticmethod
    def _scoped_booking(db, actor, booking_id, expected_state="confirmed"):
        if "booking:cancel" not in actor.scopes:
            raise NotPermitted("unavailable")
        row = db.execute("SELECT * FROM lab_bookings WHERE tenant=? AND booking_id=?",
                         (actor.tenant, booking_id)).fetchone()
        if (row is None or row["owner"] != actor.subject or row["revoked"]
                or expected_state is not None and row["state"] != expected_state):
            raise NotPermitted("unavailable")
        return row

    @staticmethod
    def _bound_proposal(db, actor, proposal_id, canonical):
        row = db.execute("SELECT * FROM lab_proposals WHERE id=?",(proposal_id,)).fetchone()
        if (row is None or (row["tenant"], row["subject"]) != actor.owner
                or row["action"] != "cancel_booking" or row["args"] != canonical):
            raise NotPermitted("unavailable")
        return row

    def synthesize_pending(self, actor: Principal, pending: Pending, *, ttl: int = 180) -> str:
        if not isinstance(pending, Pending) or type(ttl) is not int or not 1 <= ttl <= 600:
            raise NotPermitted("invalid proposal")
        canonical = arguments(pending.booking_id)
        with self._transaction() as db:
            booking = self._scoped_booking(db, actor, pending.booking_id)
            identity = uuid4().hex
            db.execute("INSERT INTO lab_proposals(id,tenant,subject,args,action,version,expires)"
                       " VALUES(?,?,?,?,'cancel_booking',?,?)",
                       (identity, actor.tenant, actor.subject, canonical, booking["version"], self.clock()+ttl))
        return identity

    def operator_decision(self, actor: Principal, identity: str, booking_id: int, *, allow: bool):
        """Host action only: UI/CLI must obtain an explicit human choice first."""
        if type(allow) is not bool:
            raise NotPermitted("explicit operator choice required")
        with self._transaction() as db:
            proposal = self._bound_proposal(db, actor, identity, arguments(booking_id))
            booking = self._scoped_booking(db, actor, booking_id)
            if (proposal["approval"] != "pending" or proposal["expires"] <= self.clock()
                    or booking["version"] != proposal["version"]):
                raise NotPermitted("proposal not current")
            db.execute("UPDATE lab_proposals SET approval=? WHERE id=?",
                       ("approved" if allow else "denied", identity))

    def execute(self, actor: Principal, identity: str, booking_id: int, *, simulate_lost_reply=False):
        """Never re-executes a finalized approval; reconcile instead."""
        with self._transaction() as db:
            proposal = self._bound_proposal(db, actor, identity, arguments(booking_id))
            booking = self._scoped_booking(db, actor, booking_id)
            if (proposal["approval"] != "approved" or proposal["expires"] <= self.clock()
                    or booking["version"] != proposal["version"]):
                raise NotPermitted("approval not current")
            version = booking["version"] + 1
            db.execute("UPDATE lab_bookings SET state='cancelled',version=? WHERE tenant=? AND booking_id=?",
                       (version, actor.tenant, booking_id))
            db.execute("INSERT INTO lab_effects VALUES(?,'cancel_booking',?,?,?)",
                       (identity, actor.tenant, booking_id, version))
            db.execute("UPDATE lab_proposals SET approval='consumed' WHERE id=?", (identity,))
        if simulate_lost_reply:
            raise UnknownOutcome("synthetic response lost after commit")
        return Effect(identity, booking_id, version)

    def reconcile(self, actor: Principal, identity: str, booking_id: int):
        with self._transaction() as db:
            self._bound_proposal(db, actor, identity, arguments(booking_id))
            self._scoped_booking(db, actor, booking_id, expected_state=None)
            row = db.execute("SELECT * FROM lab_effects WHERE proposal_id=?", (identity,)).fetchone()
            return None if row is None else Effect(identity, row["booking_id"], row["version"])

    def set_revoked_for_fixture(self, actor, booking_id, revoked):
        if type(revoked) is not bool:
            raise NotPermitted("invalid revocation")
        with self._transaction() as db:
            changed = db.execute("UPDATE lab_bookings SET revoked=?,version=version+1 "
                                 "WHERE tenant=? AND booking_id=? AND owner=?",
                                 (int(revoked),actor.tenant,booking_id,actor.subject))
            if changed.rowcount != 1:
                raise NotPermitted("unavailable")

    def count_effects(self):
        with self._db() as db:
            return db.execute("SELECT COUNT(*) FROM lab_effects").fetchone()[0]
