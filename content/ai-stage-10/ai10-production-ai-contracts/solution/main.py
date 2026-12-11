import json


PUBLIC_FIELDS = ("mode", "model_version", "prompt_version", "index_version")


def _valid_config(config):
    if config.get("mode") not in ("offline", "live"):
        return False
    for name in (*PUBLIC_FIELDS[1:], "capability"):
        value = config.get(name)
        if not isinstance(value, str) or not value.strip():
            return False
    for name in ("budget_units", "max_latency_ms"):
        value = config.get(name)
        if type(value) is not int or value < 0:
            return False
    if config["mode"] == "live":
        key = config.get("provider_api_key")
        return isinstance(key, str) and bool(key.strip())
    return True


def decide_service(config, signals, adapters):
    public = {}

    def result(status, ready=False, adapter=None):
        return {
            "status": status, "ready": ready, "adapter": adapter, "public_config": public,
        }

    if not _valid_config(config):
        return result("invalid_config")
    public.update({name: config[name] for name in PUBLIC_FIELDS})
    compatible = [
        adapter for adapter in adapters
        if adapter["mode"] == config["mode"] and config["capability"] in adapter["capabilities"]
    ]
    if not compatible:
        return result("unsupported_capability")
    eligible = [
        adapter for adapter in compatible
        if adapter["cost_units"] <= config["budget_units"]
        and adapter["latency_ms"] <= config["max_latency_ms"]
    ]
    if not eligible:
        return result("routing_limits")
    if not signals["retriever_ready"]:
        return result("retriever_unavailable")
    if config["mode"] == "live" and not signals["provider_ready"]:
        return result("provider_unavailable")
    if not signals["quota_available"]:
        return result("quota_exhausted", ready=True)
    best = min(eligible, key=lambda item: (item["latency_ms"], item["cost_units"], item["name"]))
    status = "offline_fixture" if config["mode"] == "offline" else "ready"
    return result(status, ready=True, adapter=best["name"])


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
