"""Prepare a restored database and rebuild pending deliveries before serving HTTP."""

from . import deletion_ledger
from .settings import cache, db
from .worker import index_document


def main():
    # API and worker are stopped during recovery. A failed run is safe to repeat:
    # deletes are idempotent and the worker claims the same immutable Postgres job.
    with db() as conn:
        removed = deletion_ledger.apply(conn)
        pending = conn.execute(
            "SELECT job_id FROM p9_jobs WHERE state IN ('queued', 'retrying') ORDER BY enqueued_at"
        ).fetchall()
    with cache() as store:
        keys = list(store.scan_iter(match="p9:answer:*"))
        if keys:
            store.delete(*keys)
    for job in pending:
        index_document.apply_async(args=[str(job["job_id"])], retry=False)
    print(f"Removed {removed} deleted versions. Requeued {len(pending)} pending jobs.")


if __name__ == "__main__":
    main()
