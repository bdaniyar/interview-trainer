from collections import Counter

requests = [("/hotels/{location}", 200), ("/hotels/{location}", 503),
            ("/bookings", 201), ("/hotels/{location}", 200)]
totals = Counter(route for route, _ in requests)
errors = Counter(route for route, status in requests if status >= 500)
by_route = {route: errors[route] / total for route, total in totals.items()}
incident = {"route": "/hotels/{location}", "kind": "ProviderTimeout", "release": "demo-v2"}
assert by_route[incident["route"]] == 1 / 3 and by_route["/bookings"] == 0
print(by_route, incident["kind"])
