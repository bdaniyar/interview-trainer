def show(apply_review):
    proposal = {
        "thread_id": "seminar-A", "version": 2, "reviewer": "mina",
        "expires_at": 120, "status": "pending",
    }
    examples = (
        ("current", "mina", 2),
        ("stale", "mina", 1),
        ("wrong reviewer", "dana", 2),
    )
    for name, reviewer, version in examples:
        decision = {"thread_id": "seminar-A", "version": version, "approved": True}
        try:
            result = apply_review(proposal, reviewer, decision, now=100)
        except NotImplementedError:
            print(f"{name}: not_implemented")
        else:
            print(f"{name}: {result['status']}")
