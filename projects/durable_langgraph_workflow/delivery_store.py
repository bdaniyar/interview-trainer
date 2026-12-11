"""Local P8 provider and redacted incident log. Each write commits before returning."""

from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import fcntl
import os
import sqlite3
from time import monotonic_ns, time_ns
from uuid import uuid4

from opentelemetry.context import Context
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.sdk.trace.sampling import ALWAYS_ON


@contextmanager
def lab_lock(path: Path):
    """Serialize decisions and resumes across processes sharing a local lab file."""
    lock_path = path.with_name(path.name + ".delivery.lock")
    handle = os.open(lock_path, os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(handle, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


class DeliveryStore:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection
        self.exporter = InMemorySpanExporter()
        provider = TracerProvider(resource=Resource({}), sampler=ALWAYS_ON, shutdown_on_exit=False)
        provider.add_span_processor(SimpleSpanProcessor(self.exporter))
        self.tracer = provider.get_tracer(__name__)

    def setup(self) -> None:
        self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS p8_delivery_jobs (
                thread_id TEXT PRIMARY KEY NOT NULL,
                attempted INTEGER NOT NULL DEFAULT 0 CHECK (attempted IN (0, 1))
            );
            CREATE TABLE IF NOT EXISTS p8_delivery_effects (
                receipt TEXT PRIMARY KEY NOT NULL,
                thread_id TEXT NOT NULL,
                operation_key TEXT UNIQUE,
                request_digest TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS p8_delivery_events (
                sequence INTEGER PRIMARY KEY,
                thread_id TEXT NOT NULL,
                stage TEXT NOT NULL,
                outcome TEXT NOT NULL,
                duration_us INTEGER NOT NULL
            );
        """)

    def register(self, thread_id: str, owner: tuple[str, str]) -> None:
        with self.connection:
            self.connection.execute(
                "INSERT INTO p8_threads (thread_id, tenant, subject) VALUES (?, ?, ?)",
                (thread_id, *owner),
            )
            self.connection.execute(
                "INSERT INTO p8_delivery_jobs (thread_id) VALUES (?)", (thread_id,),
            )

    def is_owned(self, thread_id: str, owner: tuple[str, str]) -> bool:
        return self.connection.execute("""
            SELECT 1 FROM p8_delivery_jobs INNER JOIN p8_threads USING (thread_id)
            WHERE thread_id = ? AND tenant = ? AND subject = ?
        """, (thread_id, *owner)).fetchone() is not None

    def claim_attempt(self, thread_id: str) -> bool:
        with self.connection:
            changed = self.connection.execute("""
                UPDATE p8_delivery_jobs SET attempted = 1
                WHERE thread_id = ? AND attempted = 0
            """, (thread_id,)).rowcount
        return changed == 1

    def apply(self, thread_id: str, key: str | None, draft: str) -> tuple[str, str]:
        """Commit a synthetic effect. The provider's unique key returns its old receipt."""
        receipt = uuid4().hex
        digest = sha256(draft.encode("utf-8")).hexdigest()
        with self.connection:
            self.connection.execute("""
                INSERT INTO p8_delivery_effects (receipt, thread_id, operation_key, request_digest)
                VALUES (?, ?, ?, ?) ON CONFLICT(operation_key) DO NOTHING
            """, (receipt, thread_id, key, digest))
            if key is not None:
                stored_receipt, stored_thread, stored_digest = self.connection.execute("""
                    SELECT receipt, thread_id, request_digest
                    FROM p8_delivery_effects WHERE operation_key = ?
                """, (key,)).fetchone()
                if (stored_thread, stored_digest) != (thread_id, digest):
                    raise ValueError("operation key does not match the stored request")
                if stored_receipt != receipt:
                    return stored_receipt, "deduplicated"
        return receipt, "committed"

    def evidence(self, thread_id: str) -> tuple[str, ...]:
        rows = self.connection.execute("""
            SELECT receipt FROM p8_delivery_effects WHERE thread_id = ?
        """, (thread_id,))
        return tuple(receipt for receipt, in rows)

    def record(self, thread_id: str, stage: str, outcome: str, started_ns: int) -> None:
        # Export only stage and outcome. Retain the monotonic interval across clock changes.
        elapsed_ns = monotonic_ns() - started_ns
        ended_at = time_ns()
        span = self.tracer.start_span(
            stage, context=Context(), attributes={"p8.outcome": outcome}, start_time=ended_at - elapsed_ns,
        )
        span.end(end_time=ended_at)
        exported, = self.exporter.get_finished_spans()
        self.exporter.clear()
        duration_us = (exported.end_time - exported.start_time) // 1_000
        with self.connection:
            self.connection.execute("""
                INSERT INTO p8_delivery_events (thread_id, stage, outcome, duration_us)
                VALUES (?, ?, ?, ?)
            """, (thread_id, exported.name, exported.attributes["p8.outcome"], duration_us))

    def timeline(self, thread_id: str) -> list[dict]:
        rows = self.connection.execute("""
            SELECT sequence, stage, outcome, duration_us FROM p8_delivery_events
            WHERE thread_id = ? ORDER BY sequence
        """, (thread_id,))
        return [
            {"sequence": sequence, "stage": stage, "outcome": outcome, "duration_us": duration_us}
            for sequence, stage, outcome, duration_us in rows
        ]
