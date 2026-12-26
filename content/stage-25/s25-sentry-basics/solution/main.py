def incident_ids(events, route, release, environment, start, end):
    return [
        item["id"]
        for item in events
        if item["route"] == route
        and item["release"] == release
        and item["environment"] == environment
        and start <= item["time"] < end
    ]
