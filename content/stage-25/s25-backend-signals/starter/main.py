from math import ceil

before = {"requests": 1200, "errors": 25}
after = {"requests": 1440, "errors": 37}
window_seconds = 60
requests = after["requests"] - before["requests"]
errors = after["errors"] - before["errors"]
request_rate = requests / window_seconds
error_ratio = errors / requests if requests else None
latencies_ms = sorted([70] * 18 + [410, 900])
p95_ms = latencies_ms[ceil(0.95 * len(latencies_ms)) - 1]
assert (request_rate, error_ratio, p95_ms) == (4.0, 0.05, 410)
print(f"{request_rate:g} req/s, {error_ratio:.0%} ошибок, p95={p95_ms} мс")
