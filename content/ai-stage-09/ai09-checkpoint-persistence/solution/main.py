import json


def plan_resume(store, owner_id, thread_id):
    key = (owner_id, thread_id)
    if key not in store:
        return {"status": "unavailable"}

    try:
        checkpoint = json.loads(store[key])
    except (ValueError, TypeError, RecursionError):
        return {"status": "invalid"}

    if not isinstance(checkpoint, dict):
        return {"status": "invalid"}
    version = checkpoint.get("state_version")
    if type(version) is not int or version != 1:
        return {"status": "invalid"}
    if "next_node" not in checkpoint or checkpoint["next_node"] not in ("answer", None):
        return {"status": "invalid"}
    next_node = checkpoint["next_node"]
    state = checkpoint.get("state")
    if not isinstance(state, dict):
        return {"status": "invalid"}
    evidence_ids = state.get("evidence_ids")
    if not isinstance(evidence_ids, list) or not all(
        isinstance(item, str) for item in evidence_ids
    ):
        return {"status": "invalid"}

    return {
        "status": "done" if next_node is None else "resume",
        "state_version": version,
        "next_node": next_node,
        "evidence_ids": evidence_ids,
    }


if __name__ == "__main__":
    checkpoints = {
        ("alice", "trip-7"): json.dumps({
            "state_version": 1,
            "next_node": "answer",
            "state": {"evidence_ids": ["doc-41"]},
        }),
    }
    result = plan_resume(checkpoints, "alice", "trip-7")
    print("Результат:", json.dumps(result, ensure_ascii=False))
