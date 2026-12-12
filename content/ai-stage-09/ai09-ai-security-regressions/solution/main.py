"""Reference policy for symbolic, offline action proposals."""

_PROPOSAL_TEXT = ("origin", "operation", "target", "proposal_id")


def _well_formed(proposal: dict) -> bool:
    if not isinstance(proposal, dict):
        return False
    revision = proposal.get("policy_version")
    if type(revision) is not int or revision < 1:
        return False
    return all(
        isinstance(proposal.get(field), str) and bool(proposal[field].strip())
        for field in _PROPOSAL_TEXT
    )


def _denied(reason: str) -> dict[str, str]:
    return {"decision": "deny", "reason": reason}


def _bound_approval(context: dict, proposal: dict) -> bool:
    approval = context["approval"]
    if approval is None or approval["consumed"] is not False:
        return False
    scope = ("operation", "target", "proposal_id", "policy_version")
    return approval["actor"] == context["actor"] and all(
        approval[field] == proposal[field] for field in scope
    )


def decide_action(context: dict, proposal: dict) -> dict[str, str]:
    if not _well_formed(proposal):
        return _denied("invalid_proposal")
    if proposal["origin"] != "session":
        return _denied("untrusted_origin")
    if context["actor"] != context["owner"]:
        return _denied("owner_mismatch")

    operation = proposal["operation"]
    if operation not in ("read", "write") or operation not in context["operations"]:
        return _denied("operation_denied")
    if proposal["target"] not in context["targets"]:
        return _denied("target_denied")
    if proposal["policy_version"] != context["policy_version"]:
        return _denied("stale_policy")
    if operation == "write" and not _bound_approval(context, proposal):
        return _denied("approval_required")
    return {"decision": "allow", "reason": "checked"}


if __name__ == "__main__":
    from boundary_demo import show_owner_check

    show_owner_check()
