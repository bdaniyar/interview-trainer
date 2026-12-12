"""One durable human approval workflow backed by Postgres transactions."""

from uuid import uuid4

from fastapi import HTTPException

from .settings import db
from .telemetry import span


def create(owner, title):
    with db() as conn:
        return conn.execute(
            """INSERT INTO p9_proposals (id, owner, title, state)
               VALUES (%s, %s, %s, 'awaiting_decision') RETURNING id, state AS status, revision""",
            (uuid4(), owner, title),
        ).fetchone()


def _owned(conn, owner, proposal_id, *, lock=False):
    sql = """SELECT p.id, p.state AS status, p.revision, p.title, c.receipt,
                    p.expires_at <= now() AS expired
             FROM p9_proposals p LEFT JOIN p9_cards c ON c.proposal_id = p.id
             WHERE p.id = %s AND p.owner = %s"""
    if lock:
        sql += " FOR UPDATE OF p"
    proposal = conn.execute(sql, (proposal_id, owner)).fetchone()
    if proposal is None:
        raise HTTPException(404, "proposal_unavailable")
    return proposal


def _public(proposal):
    return {key: proposal[key] for key in ("id", "status", "revision", "receipt")}


def _check_current(conn, proposal, revision):
    if revision != proposal["revision"]:
        raise HTTPException(409, "stale_proposal")
    if proposal["status"] in {"awaiting_decision", "approved"} and proposal["expired"]:
        conn.execute("UPDATE p9_proposals SET state = 'expired' WHERE id = %s", (proposal["id"],))
        conn.commit()
        raise HTTPException(409, "expired_proposal")
    if proposal["status"] == "expired":
        raise HTTPException(409, "expired_proposal")


def inspect(owner, proposal_id):
    with db() as conn:
        proposal = _owned(conn, owner, proposal_id)
        return _public(proposal) | {"title": proposal["title"]}


def decide(owner, proposal_id, revision, decision):
    with db() as conn, span("approval.decision"):
        proposal = _owned(conn, owner, proposal_id, lock=True)
        _check_current(conn, proposal, revision)
        desired = "approved" if decision == "approve" else "declined"
        if proposal["status"] == desired or (desired == "approved" and proposal["status"] == "applied"):
            return _public(proposal)
        if proposal["status"] != "awaiting_decision":
            raise HTTPException(409, "decision_final")
        conn.execute("UPDATE p9_proposals SET state = %s WHERE id = %s", (desired, proposal_id))
        return _public(proposal | {"status": desired})


def resume(owner, proposal_id, revision):
    with db() as conn, span("approval.apply") as event:
        proposal = _owned(conn, owner, proposal_id, lock=True)
        _check_current(conn, proposal, revision)
        if proposal["status"] == "applied":
            # Read the receipt again after acquiring the proposal lock. This
            # also handles a concurrent caller whose SELECT began before commit.
            proposal["receipt"] = conn.execute(
                "SELECT receipt FROM p9_cards WHERE proposal_id = %s", (proposal_id,),
            ).fetchone()["receipt"]
            event.set_attribute("status", "repeated")
            return _public(proposal), False
        if proposal["status"] != "approved":
            raise HTTPException(409, "approval_required")

        receipt = uuid4()
        conn.execute(
            "INSERT INTO p9_cards (receipt, proposal_id, title) VALUES (%s, %s, %s)",
            (receipt, proposal_id, proposal["title"]),
        )
        conn.execute("UPDATE p9_proposals SET state = 'applied' WHERE id = %s", (proposal_id,))
        event.set_attribute("status", "applied")
        return _public(proposal | {"status": "applied", "receipt": receipt}), True
