from copy import deepcopy
import json

import pytest

from main import summarize_observations


def observation(latency_ms=10, **overrides):
    return {
        "phase": "warm", "outcome": "ok", "streaming": False,
        "latency_ms": latency_ms, **overrides,
    }


def test_nearest_rank_sorting_and_separate_warm_cold_groups():
    rows = [observation(ms) for ms in (100, 30, 10, 40)]
    rows.append(observation(900, phase="cold"))
    original = deepcopy(rows)

    report = summarize_observations(rows)

    assert report["warm"]["latency_ms"] == {"n": 4, "p50": 30, "p95": 100}
    assert report["cold"]["latency_ms"] == {"n": 1, "p50": 900, "p95": 900}
    assert rows == original


def test_ttft_counts_only_known_streaming_samples():
    report = summarize_observations([
        observation(51, streaming=True, ttft_ms=0),
        observation(72, streaming=True, ttft_ms=40),
        observation(35, streaming=True, outcome="cancelled"),
        observation(20, outcome="error"),
    ])["warm"]

    assert report["ttft_ms"] == {"n": 2, "p50": 0, "p95": 40}
    assert report["streaming_without_ttft"] == 1
    assert report["outcomes"] == {"ok": 2, "error": 1, "cancelled": 1}


def test_zero_is_known_unknown_is_not_zero():
    report = summarize_observations([
        observation(50, usage_tokens=0, cost_micros=0, timings_ms={"queue": 0}),
        observation(60, cost_micros=None),
        observation(70, usage_tokens=4, timings_ms={"queue": 13, "tool": 2}),
    ])["warm"]

    assert report["usage_tokens"] == {"sum": 4, "known": 2, "unknown": 1}
    assert report["cost_micros"] == {"sum": 0, "known": 1, "unknown": 2}
    assert report["stages_ms"]["queue"] == {"n": 2, "p50": 0, "p95": 13}
    assert report["stages_ms"]["tool"] == {"n": 1, "p50": 2, "p95": 2}
    assert report["stages_ms"]["retrieval"] == {"n": 0, "p50": None, "p95": None}


def test_empty_group_has_no_artificial_measurements():
    report = summarize_observations([])
    assert set(report) == {"cold", "warm"}
    for group in report.values():
        assert group["requests"] == 0
        assert group["latency_ms"] == {"n": 0, "p50": None, "p95": None}
        assert group["usage_tokens"] == {"sum": None, "known": 0, "unknown": 0}


def test_report_never_uses_raw_or_unknown_fields_as_labels():
    sensitive = "synthetic-non-exportable-value"
    payload = [observation(
        111, request_id=sensitive, question=sensitive, api_key=sensitive,
        timings_ms={"provider": 5, sensitive: 99},
    )]
    report = summarize_observations(payload)
    assert sensitive not in json.dumps(report)
    assert set(report["warm"]["stages_ms"]) == {"ingest", "queue", "retrieval", "provider", "tool"}
    assert report["warm"]["stages_ms"]["provider"]["n"] == 1


@pytest.mark.parametrize("changes", [
    {"phase": "request-481"}, {"outcome": "timeout"}, {"streaming": 1},
    {"latency_ms": True}, {"latency_ms": -3}, {"latency_ms": None},
    {"streaming": False, "ttft_ms": 3}, {"streaming": True, "ttft_ms": 11},
    {"timings_ms": []}, {"timings_ms": {"provider": -1}}, {"cost_micros": True},
])
def test_invalid_known_fields_are_rejected(changes):
    with pytest.raises(ValueError):
        summarize_observations([observation(**changes)])


def test_nearest_rank_differs_from_interpolation_near_tail():
    report = summarize_observations([observation(ms) for ms in range(1, 21)])
    assert report["warm"]["latency_ms"] == {"n": 20, "p50": 10, "p95": 19}
