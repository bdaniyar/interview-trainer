"""Exercise an interrupted two-store delete against real PostgreSQL and separate SQLite."""

import os
from uuid import uuid4

import pytest

from projects.study_materials_ai_backend import deletion_ledger


@pytest.fixture
def stores(tmp_path, monkeypatch):
    if os.environ.get("P9_EXPECT_INTERNAL") != "1":
        pytest.skip("requires the disposable Compose database")
    from projects.study_materials_ai_backend.settings import db

    monkeypatch.setattr(deletion_ledger, "LEDGER_PATH", tmp_path / "receipts.sqlite3")
    with db() as conn:
        conn.execute("""CREATE TEMP TABLE p9_retention (
            singleton boolean DEFAULT TRUE PRIMARY KEY, ledger_id uuid NOT NULL
        )""")
        conn.execute("CREATE TEMP TABLE p9_jobs (job_id uuid PRIMARY KEY, document_id text NOT NULL)")
        deletion_ledger.initialize(conn)
        conn.commit()
        yield conn


def test_interrupted_delete_replays_only_the_deleted_ingestion(stores):
    old, later = uuid4(), uuid4()
    stores.execute("INSERT INTO p9_jobs VALUES (%s, 'notes')", (old,))
    stores.commit()
    jobs = stores.execute("DELETE FROM p9_jobs RETURNING job_id").fetchall()
    deletion_ledger.record(stores, jobs)
    stores.rollback()  # Simulate process loss after the SQLite commit but before the PG commit.
    assert stores.execute("SELECT job_id FROM p9_jobs").fetchone()["job_id"] == old
    stores.execute("INSERT INTO p9_jobs VALUES (%s, 'notes')", (later,))
    assert deletion_ledger.apply(stores) == 1
    assert deletion_ledger.apply(stores) == 0
    assert stores.execute("SELECT job_id FROM p9_jobs").fetchall() == [{"job_id": later}]


def test_missing_or_substituted_authority_is_not_accepted(stores, monkeypatch):
    correct = deletion_ledger.LEDGER_PATH
    other = correct.with_suffix(".other")
    monkeypatch.setattr(deletion_ledger, "LEDGER_PATH", other)
    with pytest.raises(deletion_ledger.LedgerUnavailable, match="unavailable"):
        deletion_ledger.initialize(stores)
    assert not other.exists()
    correct.replace(other)
    with deletion_ledger.open_bound(stores) as ledger, ledger:
        ledger.execute("UPDATE authority SET ledger_id = ?", (str(uuid4()),))
    with pytest.raises(deletion_ledger.LedgerUnavailable, match="does not match"):
        deletion_ledger.apply(stores)
