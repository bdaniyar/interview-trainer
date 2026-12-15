baseline = {"db_ms": 90, "network_ms": 40, "handler_ms": 10}
faster = {**baseline, "handler_ms": 2}
same_runtime_optimized = {**baseline, "db_ms": 30}
assert sum(baseline.values()) == 140
assert sum(faster.values()) == 132
assert sum(same_runtime_optimized.values()) == 80

def remote_total(transfer_ms: int) -> int:
    return sum(faster.values()) + transfer_ms

print(sum(baseline.values()), sum(faster.values()), sum(same_runtime_optimized.values()))
print("Отдельный сервис, мс", remote_total(12))
