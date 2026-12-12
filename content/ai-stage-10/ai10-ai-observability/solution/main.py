"""Build a fixed-schema report for synthetic request observations."""

PHASES = ("cold", "warm")
STAGES = ("ingest", "queue", "retrieval", "provider", "tool")
OUTCOMES = ("ok", "error", "cancelled")


def _value(value, field, *, required=False):
    if value is None and not required:
        return None
    if type(value) is not int or value < 0:
        raise ValueError(f"invalid measurement: {field}")
    return value


def _distribution(samples):
    ordered = sorted(samples)
    count = len(ordered)
    if not count:
        return {"n": 0, "p50": None, "p95": None}

    def nearest_rank(percent):
        return ordered[(percent * count + 99) // 100 - 1]

    return {"n": count, "p50": nearest_rank(50), "p95": nearest_rank(95)}


def _aggregate(values):
    known = [value for value in values if value is not None]
    return {
        "sum": sum(known) if known else None,
        "known": len(known),
        "unknown": len(values) - len(known),
    }


def summarize_observations(rows):
    if not isinstance(rows, list):
        raise ValueError("expected a list of observations")
    groups = {phase: [] for phase in PHASES}
    for row in rows:
        if not isinstance(row, dict) or row.get("phase") not in PHASES:
            raise ValueError("invalid observation phase")
        if row.get("outcome") not in OUTCOMES or type(row.get("streaming")) is not bool:
            raise ValueError("invalid outcome or streaming flag")

        latency = _value(row.get("latency_ms"), "latency_ms", required=True)
        ttft = _value(row.get("ttft_ms"), "ttft_ms")
        if ttft is not None and (not row["streaming"] or ttft > latency):
            raise ValueError("TTFT must be measured within a streaming request")

        timings = row.get("timings_ms", {})
        if not isinstance(timings, dict):
            raise ValueError("invalid stage timings")
        groups[row["phase"]].append({
            "outcome": row["outcome"],
            "streaming": row["streaming"],
            "latency": latency,
            "ttft": ttft,
            "stages": {stage: _value(timings.get(stage), stage) for stage in STAGES},
            "tokens": _value(row.get("usage_tokens"), "usage_tokens"),
            "cost": _value(row.get("cost_micros"), "cost_micros"),
        })

    report = {}
    for phase, observed in groups.items():
        streams = [row for row in observed if row["streaming"]]
        first_tokens = [row["ttft"] for row in streams if row["ttft"] is not None]
        report[phase] = {
            "requests": len(observed),
            "outcomes": {key: sum(row["outcome"] == key for row in observed) for key in OUTCOMES},
            "latency_ms": _distribution(row["latency"] for row in observed),
            "ttft_ms": _distribution(first_tokens),
            "streaming_without_ttft": len(streams) - len(first_tokens),
            "stages_ms": {
                stage: _distribution(
                    row["stages"][stage] for row in observed
                    if row["stages"][stage] is not None
                )
                for stage in STAGES
            },
            "usage_tokens": _aggregate([row["tokens"] for row in observed]),
            "cost_micros": _aggregate([row["cost"] for row in observed]),
        }
    return report


if __name__ == "__main__":
    from public_demo import show

    show(summarize_observations)
