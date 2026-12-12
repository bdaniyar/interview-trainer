import json


def ingest_progress(previous_version, target_version, total_batches, max_attempts, events):
    return {"status": "not_implemented"}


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
