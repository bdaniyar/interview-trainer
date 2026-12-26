from fastapi.testclient import TestClient


def verify_orders(app, writer):
    calls = []
    overrides = app.dependency_overrides
    missing = object()
    previous = overrides.get(writer, missing)
    overrides[writer] = lambda: calls.append
    headers = {"X-Role": "editor"}
    try:
        with TestClient(app) as client:
            response = client.post("/orders", json={"item_id": 7}, headers=headers)
            assert response.status_code == 201
            assert response.json() == {"created": 7}
            assert calls == [7]

            invalid = client.post("/orders", json={"item_id": 0}, headers=headers)
            assert invalid.status_code == 422
            assert calls == [7]

            denied = client.post("/orders", json={"item_id": 8})
            assert denied.status_code == 403
            assert calls == [7]
    finally:
        if previous is missing:
            overrides.pop(writer, None)
        else:
            overrides[writer] = previous
