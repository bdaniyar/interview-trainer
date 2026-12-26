"""Run inside booking. Only synthetic data and private service names."""
from datetime import UTC, datetime
import json
from time import monotonic, sleep, time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BOOKING = "http://127.0.0.1:8000"
GRAFANA = "http://grafana:3000"
PROM = "http://prometheus:9090/api/v1"
ROUTE = "/prometheus/get_error"
RELEASE = "hotel@47f1feb8-lab"
STEP = 5


def query(url, body=None):
    request = Request(url)
    if body:
        request.add_header("Content-Type", "application/json")
        request.data = json.dumps(body).encode()
    with urlopen(request, timeout=5) as response:
        return json.load(response)


def wait_ready():
    until = monotonic() + 90
    while monotonic() < until:
        try:
            board = query(GRAFANA + "/api/dashboards/uid/hotel-lab")
            panel, = board["dashboard"]["panels"]
            target, = panel["targets"]
            params = urlencode({"query": target["expr"]})
            series = query(PROM + "/query?" + params)["data"]["result"]
            if series:
                return board["meta"]["url"], panel, target
        except (URLError, ConnectionError):
            pass
        sleep(1)
    raise RuntimeError("Check Grafana provisioning and the Prometheus target")


def main():
    path, panel, target = wait_ready()
    # Allow two points before and after the step in the chart.
    start = (int(time()) // STEP + 1) * STEP
    sleep(start + STEP + 1 - time())
    seen = {item["id"] for item in query(BOOKING + "/events")}
    try:
        query(BOOKING + ROUTE)
    except HTTPError as error:
        if error.code != 500 or json.load(error) != {"error": "controlled failure"}:
            raise
    else:
        raise RuntimeError("Expected HTTP 500")

    end = start + 4 * STEP
    sleep(max(0, end + 1 - time()))
    params = urlencode({"query": target["expr"], "start": start, "end": end, "step": STEP})
    series, = query(PROM + "/query_range?" + params)["data"]["result"]
    points = [(int(t * 1000), int(value)) for t, value in series["values"]]
    labels = series["metric"]
    assert labels["handler"] == ROUTE and labels["release"] == RELEASE
    assert labels["method"] == "GET" and labels["status"] == "500"
    assert points[-1][1] == points[0][1] + 1

    result = query(GRAFANA + "/api/ds/query", {
        "from": str(start * 1000), "to": str(end * 1000),
        "queries": [{**target, "datasource": panel["datasource"], "intervalMs": STEP * 1000}],
    })
    frame, = result["results"]["A"]["frames"]
    assert frame["schema"]["fields"][1]["labels"] == labels
    assert list(zip(*frame["data"]["values"])) == points

    event, = [item for item in query(BOOKING + "/events") if item["id"] not in seen]
    timestamp = datetime.fromisoformat(event["time"]).timestamp()
    assert start <= timestamp <= end
    assert event["handler"] == labels["handler"] and event["release"] == labels["release"]
    assert event["type"] == "ZeroDivisionError" and event["function"] == "get_error"
    print("Prometheus = Grafana", labels, points)
    print("Local Sentry envelope", event)
    print("UTC", datetime.fromtimestamp(start, UTC), datetime.fromtimestamp(end, UTC))
    print(f"http://127.0.0.1:13220{path}?from={start * 1000}&to={end * 1000}")


if __name__ == "__main__":
    main()
