import json


def decide_service(config, signals, adapters):
    return {"status": "not_implemented"}


if __name__ == "__main__":
    settings = {
        "mode": "offline", "model_version": "m2", "prompt_version": "p4",
        "index_version": "i7", "capability": "citations",
        "budget_units": 6, "max_latency_ms": 100,
    }
    observed = {"retriever_ready": True, "provider_ready": False, "quota_available": True}
    fixtures = [
        {"name": "fast", "mode": "offline", "capabilities": ["text"], "latency_ms": 20, "cost_units": 1},
        {"name": "grounded", "mode": "offline", "capabilities": ["citations"], "latency_ms": 70, "cost_units": 4},
    ]
    print(json.dumps(decide_service(settings, observed, fixtures), ensure_ascii=False, sort_keys=True))
