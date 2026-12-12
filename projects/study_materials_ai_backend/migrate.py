"""Idempotent installation for the local P9 database."""

from . import deletion_ledger
from .settings import db


SCHEMA = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS p9_schema (
    version integer PRIMARY KEY CHECK (version = 1)
);
INSERT INTO p9_schema VALUES (1) ON CONFLICT DO NOTHING;

CREATE TABLE IF NOT EXISTS p9_retention (
    singleton boolean PRIMARY KEY DEFAULT TRUE CHECK (singleton),
    ledger_id uuid NOT NULL
);

CREATE TABLE IF NOT EXISTS p9_jobs (
    owner text NOT NULL,
    document_id text NOT NULL,
    version integer NOT NULL CHECK (version > 0),
    job_id uuid NOT NULL UNIQUE,
    digest text NOT NULL,
    body text NOT NULL,
    fail_once boolean NOT NULL DEFAULT false,
    state text NOT NULL DEFAULT 'queued'
        CHECK (state IN ('queued', 'retrying', 'indexed', 'superseded', 'cancelled', 'failed')),
    attempts integer NOT NULL DEFAULT 0,
    enqueued_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (owner, document_id, version)
);
CREATE TABLE IF NOT EXISTS p9_chunks (
    owner text NOT NULL,
    document_id text NOT NULL,
    version integer NOT NULL,
    body text NOT NULL,
    embedding vector(64) NOT NULL,
    PRIMARY KEY (owner, document_id, version),
    FOREIGN KEY (owner, document_id, version)
        REFERENCES p9_jobs (owner, document_id, version) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS p9_heads (
    owner text NOT NULL,
    document_id text NOT NULL,
    version integer NOT NULL,
    PRIMARY KEY (owner, document_id),
    FOREIGN KEY (owner, document_id, version)
        REFERENCES p9_chunks (owner, document_id, version) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS p9_proposals (
    id uuid PRIMARY KEY,
    owner text NOT NULL,
    title text NOT NULL,
    state text NOT NULL CHECK (state IN ('awaiting_decision', 'approved', 'declined', 'applied', 'expired')),
    revision integer NOT NULL DEFAULT 1,
    expires_at timestamptz NOT NULL DEFAULT now() + interval '15 minutes'
);
CREATE TABLE IF NOT EXISTS p9_cards (
    receipt uuid PRIMARY KEY,
    proposal_id uuid UNIQUE NOT NULL REFERENCES p9_proposals(id) ON DELETE CASCADE,
    title text NOT NULL
);
"""


def main():
    with db() as connection:
        connection.execute(SCHEMA)
        deletion_ledger.initialize(connection)


if __name__ == "__main__":
    main()
