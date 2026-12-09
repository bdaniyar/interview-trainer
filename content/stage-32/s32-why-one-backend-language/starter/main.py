baseline = {"db_ms": 90, "network_ms": 40, "handler_ms": 10}
faster = {**baseline, "handler_ms": 2}
same_runtime_optimized = {**baseline, "db_ms": 30}
assert sum(baseline.values()) == 140
assert sum(faster.values()) == 132
assert sum(same_runtime_optimized.values()) == 80
print("140 → 132 мс от handler; 140 → 80 мс при изменении чтения")
