"""Bounded Celery delivery. Postgres records the durable job result."""

from celery import Celery
from celery.exceptions import SoftTimeLimitExceeded
from psycopg import OperationalError

from .index import index_job
from .settings import BROKER_URL, db
from .telemetry import propagation, span


celery_app = Celery("pythoria.p9", broker=BROKER_URL)
celery_app.conf.update(
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_ignore_result=True,
    worker_prefetch_multiplier=1,
    task_soft_time_limit=8,
    task_time_limit=12,
    broker_transport_options={"visibility_timeout": 30, "socket_timeout": 2, "socket_connect_timeout": 2},
    broker_connection_timeout=2,
    task_routes={"p9.index_document": {"queue": "study-index"}},
)


@celery_app.task(name="p9.index_document", bind=True, max_retries=3)
def index_document(self, job_id):
    parent = propagation.extract(self.request.headers or {})
    with span("queue.consume", context=parent):
        try:
            retry = index_job(job_id)
        except (OperationalError, SoftTimeLimitExceeded) as exc:
            if self.request.retries >= self.max_retries:
                # If Postgres is still down, the queued/retrying row remains repairable.
                with db() as conn:
                    conn.execute(
                        """UPDATE p9_jobs SET state = 'failed'
                           WHERE job_id = %s AND state IN ('queued', 'retrying')""",
                        (job_id,),
                    )
                return
            raise self.retry(exc=exc, countdown=1) from None
        if retry:
            raise self.retry(countdown=2)
