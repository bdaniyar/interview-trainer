"""Deterministic local embeddings and atomic activation."""

from hashlib import blake2b
import json
import math
import re

from .settings import db
from .telemetry import span


class DemonstrationRollback(Exception):
    pass


MAX_ATTEMPTS = 4


def terms(text):
    return {word for word in re.findall(r"[^\W_]+", text.casefold()) if len(word) > 2}


def embedding(text):
    coordinates = [0] * 64
    for word in terms(text):
        item = blake2b(word.encode(), digest_size=1).digest()
        coordinates[item[0] % len(coordinates)] += 1
    norm = math.sqrt(sum(value * value for value in coordinates))
    return json.dumps([value / norm for value in coordinates] if norm else [1, *coordinates[1:]])


def index_job(job_id):
    job_id = str(job_id)
    with db() as conn, span("index.activate") as event:
        # A session lock covers the committed attempt counter and the later
        # activation transaction. PostgreSQL releases it if the worker dies.
        lock = conn.execute("SELECT pg_try_advisory_lock(hashtextextended(%s, 0)) AS acquired", (job_id,))
        if not lock.fetchone()["acquired"]:
            return False
        job = conn.execute(
            """SELECT *, extract(epoch FROM (now() - enqueued_at)) * 1000 AS queue_ms
               FROM p9_jobs WHERE job_id = %s FOR UPDATE""",
            (job_id,),
        ).fetchone()
        if job is None or job["state"] not in {"queued", "retrying"}:
            return False

        if job["attempts"] >= MAX_ATTEMPTS:
            conn.execute("UPDATE p9_jobs SET state = 'failed' WHERE job_id = %s", (job_id,))
            event.set_attribute("status", "failed")
            return False
        attempt = job["attempts"] + 1
        conn.execute("UPDATE p9_jobs SET attempts = %s WHERE job_id = %s", (attempt, job_id))
        conn.commit()

        # A cancellation or deletion may have committed after the attempt was
        # recorded, so lock and validate again before modifying the index.
        state = conn.execute("SELECT state FROM p9_jobs WHERE job_id = %s FOR UPDATE", (job_id,)).fetchone()
        if state is None or state["state"] not in {"queued", "retrying"}:
            return False
        identity = (job["owner"], job["document_id"], job["version"])
        event.set_attribute("queue_wait_ms", float(job["queue_ms"]))
        event.set_attribute("attempt", attempt)
        try:
            # The savepoint keeps an interrupted chunk from becoming queryable.
            with conn.transaction():
                conn.execute(
                    """INSERT INTO p9_chunks (owner, document_id, version, body, embedding)
                       VALUES (%s, %s, %s, %s, %s::vector)
                       ON CONFLICT (owner, document_id, version) DO NOTHING""",
                    (*identity, job["body"], embedding(job["body"])),
                )
                if job["fail_once"] and attempt == 1:
                    raise DemonstrationRollback
                active = conn.execute(
                    """INSERT INTO p9_heads AS old (owner, document_id, version) VALUES (%s, %s, %s)
                       ON CONFLICT (owner, document_id) DO UPDATE SET version = excluded.version
                       WHERE old.version < excluded.version
                       RETURNING version""",
                    identity,
                ).fetchone()
        except DemonstrationRollback:
            conn.execute(
                "UPDATE p9_jobs SET state = 'retrying' WHERE job_id = %s",
                (job_id,),
            )
            event.set_attribute("status", "retrying")
            return True

        status = "indexed" if active else "superseded"
        conn.execute(
            "UPDATE p9_jobs SET state = %s WHERE job_id = %s",
            (status, job_id),
        )
        event.set_attribute("status", status)
        return False


def active_fingerprint(conn, owner):
    rows = conn.execute(
        """SELECT h.document_id, h.version, j.digest FROM p9_heads h
           JOIN p9_jobs j USING (owner, document_id, version)
           WHERE h.owner = %s ORDER BY h.document_id""",
        (owner,),
    ).fetchall()
    return [[row["document_id"], row["version"], row["digest"]] for row in rows]


def find_context(conn, owner, question):
    with span("retrieval.pgvector"):
        rows = conn.execute(
            """SELECT h.document_id, h.version, c.body,
                      c.embedding <=> %s::vector AS distance
               FROM p9_heads h JOIN p9_chunks c USING (owner, document_id, version)
               WHERE h.owner = %s ORDER BY distance, h.document_id""",
            (embedding(question), owner),
        )
        query_terms = terms(question)
        for row in rows:
            if row["distance"] < 0.83 and query_terms & terms(row["body"]):
                return row
    return None
