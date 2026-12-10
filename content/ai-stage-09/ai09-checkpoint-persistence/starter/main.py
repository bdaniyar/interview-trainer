import json


def plan_resume(store, owner_id, thread_id):
    return {"status": "not_implemented"}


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
