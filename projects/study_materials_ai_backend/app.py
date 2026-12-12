"""Local, synthetic Study Materials AI Backend."""

from contextlib import asynccontextmanager
from hashlib import sha256
import sqlite3
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from kombu.exceptions import OperationalError as BrokerError
from psycopg import Error as DatabaseError
from pydantic import BaseModel, ConfigDict, Field
from redis.exceptions import RedisError

from . import deletion_ledger, workflow
from .service import answer_question, reserve
from .settings import ACTORS, FAULTS, MODEL_VERSION, cache, db
from .telemetry import span, task_headers
from .worker import index_document


@asynccontextmanager
async def lifespan(_app):
    # Never serve an old snapshot or a half-finished delete until the trusted ledger is applied.
    with db() as conn:
        deletion_ledger.apply(conn)
    yield


app = FastAPI(lifespan=lifespan, title="P9 Study Materials AI Backend", version="1.0", docs_url=None, redoc_url=None)
DocumentID = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9-]{0,47}$")]
Version = Annotated[int, Field(strict=True, ge=1, le=2_147_483_647)]


class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Ingest(Payload):
    id: DocumentID
    text: Annotated[str, Field(min_length=3, max_length=2400)]
    version: Version
    fail_once: bool = False


class Question(Payload):
    question: Annotated[str, Field(min_length=3, max_length=360)]


class Proposal(Payload):
    title: Annotated[str, Field(min_length=3, max_length=160)]


class Decision(Payload):
    revision: Version
    decision: Literal["approve", "decline"]


class Resume(Payload):
    revision: Version
    fail_after_commit: bool = False


def current_actor(x_lab_actor: Annotated[str | None, Header()] = None):
    if x_lab_actor not in ACTORS:
        raise HTTPException(401, "synthetic_actor_required")
    return x_lab_actor


Owner = Annotated[str, Depends(current_actor)]


@app.exception_handler(RequestValidationError)
async def invalid_input(_request, _error):
    return JSONResponse({"detail": "invalid_input"}, status_code=422)


@app.exception_handler(deletion_ledger.LedgerUnavailable)
@app.exception_handler(sqlite3.Error)
@app.exception_handler(RedisError)
@app.exception_handler(DatabaseError)
async def dependency_unavailable(_request, _error):
    return JSONResponse({"detail": "dependency_unavailable"}, status_code=503)


@app.middleware("http")
async def http_trace(request: Request, call_next):
    with span("http.request") as event:
        result = await call_next(request)
        event.set_attribute("http_status", result.status_code)
        event.set_attribute("route", getattr(request.scope.get("route"), "path", "unmatched"))
        return result


@app.get("/health")
def health():
    with db() as conn, cache() as redis:
        ready = conn.execute("SELECT version FROM p9_schema").fetchone()
        if not ready or ready["version"] != 1 or not redis.ping():
            raise HTTPException(503, "dependency_unavailable")
    return {"status": "ok", "model_version": MODEL_VERSION, "mode": "synthetic_offline"}


@app.post("/documents", status_code=202)
def enqueue(payload: Ingest, owner: Owner):
    if payload.fail_once and not FAULTS:
        raise HTTPException(422, "faults_disabled")
    digest = sha256(payload.text.encode()).hexdigest()
    identity = (owner, payload.id, payload.version)
    with db() as conn, span("ingest.record"):
        conn.execute(
            """INSERT INTO p9_jobs (owner, document_id, version, job_id, digest, body, fail_once)
               VALUES (%s, %s, %s, %s, %s, %s, %s)
               ON CONFLICT (owner, document_id, version) DO NOTHING""",
            (*identity, uuid4(), digest, payload.text, payload.fail_once),
        )
        job = conn.execute(
            """SELECT job_id, digest, state, fail_once FROM p9_jobs
               WHERE owner = %s AND document_id = %s AND version = %s""",
            identity,
        ).fetchone()
        if job["digest"] != digest or job["fail_once"] != payload.fail_once:
            raise HTTPException(409, "document_version_conflict")

    if job["state"] in {"queued", "retrying"}:
        try:
            with span("queue.publish"):
                index_document.apply_async(
                    args=[str(job["job_id"])], headers=task_headers(), retry=False,
                )
        except (BrokerError, RedisError, OSError):
            # The client can resubmit the same canonical version after recovery.
            raise HTTPException(503, "job_saved_queue_unavailable") from None
    return {"job_id": job["job_id"], "status": job["state"]}


@app.get("/jobs/{job_id}")
def job_status(job_id: UUID, owner: Owner):
    with db() as conn:
        job = conn.execute(
            """SELECT job_id AS id, state AS status, attempts FROM p9_jobs
               WHERE owner = %s AND job_id = %s""",
            (owner, job_id),
        ).fetchone()
    if job is None:
        raise HTTPException(404, "job_unavailable")
    return job


@app.post("/jobs/{job_id}/cancel")
def cancel(job_id: UUID, owner: Owner):
    with db() as conn:
        job = conn.execute(
            "SELECT state FROM p9_jobs WHERE owner = %s AND job_id = %s FOR UPDATE",
            (owner, job_id),
        ).fetchone()
        if job is None:
            raise HTTPException(404, "job_unavailable")
        if job["state"] not in {"queued", "retrying", "cancelled"}:
            raise HTTPException(409, "job_already_finished")
        conn.execute("UPDATE p9_jobs SET state = 'cancelled' WHERE job_id = %s", (job_id,))
    return {"status": "cancelled"}


@app.get("/documents/{document_id}")
def read_document(document_id: DocumentID, owner: Owner):
    with db() as conn, span("tool.read_document"):
        document = conn.execute(
            """SELECT c.document_id, c.version, c.body
               FROM p9_heads h JOIN p9_chunks c USING (owner, document_id, version)
               WHERE h.owner = %s AND h.document_id = %s""",
            (owner, document_id),
        ).fetchone()
    if document is None:
        raise HTTPException(404, "document_unavailable")
    return document


@app.delete("/documents/{document_id}", status_code=204)
def delete_document(document_id: DocumentID, owner: Owner):
    with db() as conn:
        deleted = conn.execute(
            "DELETE FROM p9_jobs WHERE owner = %s AND document_id = %s RETURNING job_id",
            (owner, document_id),
        )
        jobs = deleted.fetchall()
        if not jobs:
            raise HTTPException(404, "document_unavailable")
        deletion_ledger.record(conn, jobs)
    return Response(status_code=204)


@app.post("/answers")
def answers(payload: Question, owner: Owner):
    if not reserve(owner):
        raise HTTPException(429, "quota_exhausted")
    result = answer_question(owner, payload.question)
    if result["status"] == "generation_rejected":
        return JSONResponse(result, status_code=502)
    return result


@app.post("/proposals", status_code=201)
def create_proposal(payload: Proposal, owner: Owner):
    return workflow.create(owner, payload.title)


@app.get("/proposals/{proposal_id}")
def inspect_proposal(proposal_id: UUID, owner: Owner):
    return workflow.inspect(owner, proposal_id)


@app.post("/proposals/{proposal_id}/decision")
def decide_proposal(proposal_id: UUID, payload: Decision, owner: Owner):
    return workflow.decide(owner, proposal_id, payload.revision, payload.decision)


@app.post("/proposals/{proposal_id}/resume")
def resume_proposal(proposal_id: UUID, payload: Resume, owner: Owner):
    if payload.fail_after_commit and not FAULTS:
        raise HTTPException(422, "faults_disabled")
    result, applied = workflow.resume(owner, proposal_id, payload.revision)
    if applied and payload.fail_after_commit:
        raise HTTPException(500, "simulated_reply_loss")
    return result
