"""Approval policy over trusted application state, not an authentication system."""


def apply_review(pending: dict, reviewer: str, decision: dict, *, now: int) -> dict:
    updated = pending.copy()
    if (
        pending["status"] != "pending"
        or reviewer != pending["reviewer"]
        or decision.get("thread_id") != pending["thread_id"]
        or type(decision.get("version")) is not int
        or decision["version"] != pending["version"]
        or type(decision.get("approved")) is not bool
    ):
        return updated
    if now >= pending["expires_at"]:
        updated["status"] = "expired"
    else:
        updated["status"] = "approved" if decision["approved"] else "rejected"
    return updated


if __name__ == "__main__":
    from demo import show
    show(apply_review)
