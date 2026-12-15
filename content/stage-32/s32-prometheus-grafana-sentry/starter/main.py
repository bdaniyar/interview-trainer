# Для каждого маршрута две пары (всего, ошибки 5xx) в моменты 10 и 15.
samples = {
    "/hotels": ((4000, 90), (5000, 110)),
    "/bookings": ((800, 30), (820, 35)),
}
for route, ((total, errors), (new_total, new_errors)) in samples.items():
    requests = new_total - total
    if requests:
        print(route, (new_errors - errors) / requests)

# Минута, маршрут, релиз, группа ошибок
incidents = [
    (9, "/bookings", "v2", "Timeout"),
    (12, "/bookings", "v1", "ReadError"),
    (14, "/bookings", "v2", "PoolTimeout"),
]
for minute, route, version, group in incidents:
    if 10 <= minute < 15 and route == "/bookings" and version == "v2":
        print(group)
