import pytest

from main import decide_service


CONFIG = {
    "mode": "live", "model_version": "model-v3", "prompt_version": "prompt-v2",
    "index_version": "index-v11", "capability": "structured",
    "budget_units": 8, "max_latency_ms": 75, "provider_api_key": "provider-secret-fixture",
}
SIGNALS = {"retriever_ready": True, "provider_ready": True, "quota_available": True}


def adapter(name="normal", mode="live", capabilities=("structured",), latency=55, cost=6):
    return {
        "name": name, "mode": mode, "capabilities": list(capabilities),
        "latency_ms": latency, "cost_units": cost,
    }


def public(config):
    return {field: config[field] for field in ("mode", "model_version", "prompt_version", "index_version")}


@pytest.mark.parametrize(
    ("field", "value"),
    [("mode", "preview"), ("model_version", " "), ("prompt_version", 2),
     ("index_version", None), ("capability", ""), ("budget_units", True),
     ("max_latency_ms", -1), ("provider_api_key", None)],
    ids=("unknown-mode", "blank-model", "numeric-prompt", "missing-index",
         "empty-capability", "boolean-budget", "negative-latency", "missing-provider-key"),
)
def test_invalid_configuration_fails_before_runtime_signals(field, value):
    assert decide_service(CONFIG | {field: value}, {}, []) == {
        "status": "invalid_config", "ready": False, "adapter": None, "public_config": {},
    }


@pytest.mark.parametrize(
    ("signals", "candidates", "status", "ready"),
    [
        (SIGNALS, [adapter(capabilities=("text",)), adapter(mode="offline")], "unsupported_capability", False),
        (SIGNALS, [adapter(latency=76), adapter(cost=9)], "routing_limits", False),
        (SIGNALS | {"retriever_ready": False, "provider_ready": False}, [adapter()], "retriever_unavailable", False),
        (SIGNALS | {"provider_ready": False, "quota_available": False}, [adapter()], "provider_unavailable", False),
        (SIGNALS | {"quota_available": False}, [adapter()], "quota_exhausted", True),
    ],
)
def test_configuration_and_runtime_failure_matrix(signals, candidates, status, ready):
    assert decide_service(CONFIG, signals, candidates) == {
        "status": status, "ready": ready, "adapter": None, "public_config": public(CONFIG),
    }


def test_constrained_route_orders_latency_then_cost_then_name():
    candidates = [
        adapter("text", capabilities=("text",), latency=1, cost=1),
        adapter("offline", mode="offline", latency=1, cost=1),
        adapter("too-expensive", latency=10, cost=9),
        adapter("expensive", latency=54, cost=7),
        adapter("beta", latency=54, cost=6),
        adapter("alpha", latency=54, cost=6),
        adapter("slower", latency=55, cost=3),
    ]
    assert decide_service(CONFIG, SIGNALS, candidates) == {
        "status": "ready", "ready": True, "adapter": "alpha", "public_config": public(CONFIG),
    }


def test_at_latency_and_budget_boundary():
    result = decide_service(CONFIG, SIGNALS, [adapter("on-boundary", latency=75, cost=8)])
    assert result["status"] == "ready"
    assert result["adapter"] == "on-boundary"


def test_offline_uses_fixture_with_unavailable_live_provider():
    config = public(CONFIG) | {"mode": "offline", "capability": "structured",
                               "budget_units": 0, "max_latency_ms": 0, "internal_token": "demo-secret"}
    candidates = [adapter(), adapter("fixture", mode="offline", latency=0, cost=0)]
    result = decide_service(config, SIGNALS | {"provider_ready": False}, candidates)
    assert result == {
        "status": "offline_fixture", "ready": True, "adapter": "fixture", "public_config": public(config),
    }
