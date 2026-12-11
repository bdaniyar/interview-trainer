from copy import deepcopy

import pytest

from main import merge_events, run_policy_graph


def test_merge_preserves_order_and_legitimate_repeated_events():
    previous = ["fetch", "fetch"]
    update = ["verify", "fetch"]

    assert merge_events(previous, update) == ["fetch", "fetch", "verify", "fetch"]
    assert previous == ["fetch", "fetch"]
    assert update == ["verify", "fetch"]


def test_merge_returns_new_list_when_one_input_is_empty():
    previous, update = ["collect"], ["verify"]
    matches_previous = merge_events(previous, [])
    matches_update = merge_events([], update)

    assert matches_previous == previous
    assert matches_update == update
    assert matches_previous is not previous
    assert matches_update is not update


def test_answer_uses_only_evidence_about_the_requested_topic():
    records = {
        "airport-shuttle": {"text": "Every hour.", "source": "rules-v2#shuttle"},
        "bike-storage": {
            "text": "Open 24 hours.",
            "source": "rules-v2#cycles",
            "draft": "old schedule",
        },
    }
    original = deepcopy(records)

    assert run_policy_graph("  bike-storage  ", records) == {
        "topic": "bike-storage",
        "evidence": {"text": "Open 24 hours.", "source": "rules-v2#cycles"},
        "route": "answer",
        "result": "Open 24 hours.",
        "events": ["intake", "retrieve", "answer"],
    }
    assert records == original


def test_absent_topic_has_neither_answer_nor_source():
    records = {"luggage": {"text": "Ask reception.", "source": "faq#bags"}}

    assert run_policy_graph("pool-hours", records) == {
        "topic": "pool-hours",
        "evidence": None,
        "route": "abstain",
        "result": None,
        "events": ["intake", "retrieve", "abstain"],
    }


def test_invocations_do_not_share_evidence_or_events():
    records = {"quiet-hours": {"text": "22:00–07:00.", "source": "house-rules#quiet"}}
    first = run_policy_graph("quiet-hours", records)
    missing = run_policy_graph("wheelchair", records)
    repeated = run_policy_graph("quiet-hours", records)

    assert first == repeated
    assert repeated["events"] == ["intake", "retrieve", "answer"]
    assert missing["evidence"] is None
    assert missing["events"] == ["intake", "retrieve", "abstain"]
    first["events"].append("test-only")
    first["evidence"]["source"] = "test-only"
    assert repeated["events"] == ["intake", "retrieve", "answer"]
    assert repeated["evidence"]["source"] == "house-rules#quiet"
    assert records["quiet-hours"]["source"] == "house-rules#quiet"


@pytest.mark.parametrize("topic", [" \t", 7], ids=["blank", "not-a-string"])
def test_invalid_topic_is_reported(topic):
    with pytest.raises(ValueError):
        run_policy_graph(topic, {})


@pytest.mark.parametrize(
    "records",
    [
        [],
        {"checkout": {"text": "Before noon."}},
        {"checkout": {"text": "  ", "source": "faq#checkout"}},
    ],
    ids=["not-a-mapping", "source-missing", "text-blank"],
)
def test_invalid_matching_record_is_not_published_as_evidence(records):
    with pytest.raises(ValueError):
        run_policy_graph("checkout", records)
