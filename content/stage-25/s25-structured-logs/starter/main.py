def access_line(record):
    raise NotImplementedError


import json

if __name__ == "__main__":
    lines = [
        '{"request_id":"r2","event":"start"}',
        '{"request_id":"r1","event":"end","duration_ms":710}',
        '{"request_id":"r2","event":"end","duration_ms":85}',
    ]
    for line in lines:
        item = json.loads(line)
        if item["event"] == "end" and item["duration_ms"] > 500:
            print(item["request_id"], item["duration_ms"])


if __name__ == "__main__":
    try:
        print(access_line({"request_id": "q7", "route": "/orders", "status": 201, "cookie": "demo"}))
    except NotImplementedError:
        print("Допиши задание в начале main.py")
