import json


def ingest_progress(previous_version, target_version, total_batches, max_attempts, events):
    active_version = previous_version
    attempt = 1
    staged_batches = set()
    status = "staging"

    for event in events:
        action = event["type"]
        if action == "cancel":
            status = "cancelled"
            break
        if event["attempt"] != attempt:
            continue
        if action == "batch":
            index = event["index"]
            if 0 <= index < total_batches:
                staged_batches.add(index)
        elif action == "retry":
            if attempt == max_attempts:
                status = "failed"
                break
            attempt += 1
        elif action == "activate" and len(staged_batches) == total_batches:
            active_version = target_version
            status = "active"
            break

    return {
        "status": status,
        "active_version": active_version,
        "attempt": attempt,
        "staged_batches": sorted(staged_batches),
    }


if __name__ == "__main__":
    delivery = [
        {"type": "batch", "attempt": 1, "index": 0},
        {"type": "activate", "attempt": 1},
        {"type": "retry", "attempt": 1},
        {"type": "batch", "attempt": 2, "index": 1},
        {"type": "activate", "attempt": 2},
    ]
    result = ingest_progress("v1", "v2", 2, 2, delivery)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
