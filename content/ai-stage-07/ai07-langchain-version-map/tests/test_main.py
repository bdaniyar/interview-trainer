import pytest

from main import migration_map


def test_provider_and_retrieval_preserve_checks():
    assert migration_map(["retrieval", "provider"], ["chat_model"]) == [
        {"component": "retrieval", "adapter": "direct", "app_checks": ["authorization", "provenance"]},
        {"component": "provider", "adapter": "chat_model", "app_checks": ["deadline", "usage", "errors"]},
    ]


def test_tools_and_middleware_do_not_own_policy():
    assert migration_map(("request_policy", "booking_lookup", "chat_input"), ("tool", "middleware", "messages")) == [
        {"component": "request_policy", "adapter": "middleware", "app_checks": ["deadline", "authorization", "errors"]},
        {"component": "booking_lookup", "adapter": "tool", "app_checks": ["authorization", "validation"]},
        {"component": "chat_input", "adapter": "messages", "app_checks": ["validation"]},
    ]


def test_empty_and_different_capability_sets():
    assert migration_map([], ["retriever"]) == []
    assert migration_map(["provider"], [])[0]["adapter"] == "direct"
    assert migration_map(["retrieval"], ["retriever"])[0]["adapter"] == "retriever"


@pytest.mark.parametrize("components,capabilities", [
    (["missing"], []), (["retrieval", "retrieval"], []), ("provider", []),
    (["retrieval"], ["langchain-classic"]), ([], ["tool", "tool"]), ([], None),
    ([{}], []), ([], [True]),
])
def test_invalid_identifiers(components, capabilities):
    with pytest.raises(ValueError):
        migration_map(components, capabilities)
