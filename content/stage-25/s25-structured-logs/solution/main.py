import json


def access_line(record):
    event = {
        "event": "http_finished",
        "request_id": record["request_id"],
        "route": record["route"],
        "status": record["status"],
    }
    return json.dumps(event)
