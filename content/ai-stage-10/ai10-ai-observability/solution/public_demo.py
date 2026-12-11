"""Open synthetic wiring for Run."""

import json


def show_worked_example():
    times_ms = [200, 40, 90, 50, 80]
    ordered = sorted(times_ms)
    rank = (95 * len(ordered) + 99) // 100
    print(len(ordered), ordered[rank - 1])


ROWS = [
    {"phase": "warm", "outcome": "ok", "streaming": True, "latency_ms": 90,
     "ttft_ms": 25, "timings_ms": {"retrieval": 12, "provider": 65},
     "usage_tokens": 36, "cost_micros": 4},
    {"phase": "warm", "outcome": "cancelled", "streaming": True, "latency_ms": 40},
    {"phase": "cold", "outcome": "ok", "streaming": False, "latency_ms": 180,
     "usage_tokens": 0, "cost_micros": 0},
]


def show(summarize):
    try:
        report = summarize(ROWS)
    except NotImplementedError:
        print("Результат примера из урока:")
        show_worked_example()
        print("Входы практики:")
        print("Входной набор:")
        print(json.dumps(ROWS, ensure_ascii=False, indent=2))
        print("Дополни summarize_observations, чтобы увидеть сводку по запросам.")
        return

    print(json.dumps({
        "warm_latency": report["warm"]["latency_ms"],
        "warm_ttft": report["warm"]["ttft_ms"],
        "warm_usage": report["warm"]["usage_tokens"],
        "cold_latency": report["cold"]["latency_ms"],
    }, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    from main import summarize_observations

    show(summarize_observations)
