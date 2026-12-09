from collections import Counter

requests = [
    {"trace_id": "t-71", "route": "/bookings/{id}", "status": 503},
    {"trace_id": "t-72", "route": "/bookings/{id}", "status": 502},
    {"trace_id": "t-73", "route": "/bookings/{id}", "status": 200},
]
by_route_and_status = Counter((row["route"], f"{row['status'] // 100}xx") for row in requests)
assert by_route_and_status[("/bookings/{id}", "5xx")] == 2
error_log = {"event": "provider_timeout", "trace_id": "t-71", "provider": "inventory"}
trace = {"trace_id": "t-71", "root_ms": 540, "provider_span_ms": 470}
assert error_log["trace_id"] == trace["trace_id"]
print(by_route_and_status)
