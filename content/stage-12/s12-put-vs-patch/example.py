import json

for body in ['{}', '{"notify":null}', '{"notify":false}']:
    data = json.loads(body)
    print("notify" in data, data.get("notify"))
