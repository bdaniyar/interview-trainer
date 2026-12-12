from fastapi import HTTPException
from fastapi.testclient import TestClient
import main

client = TestClient(main.app)


def test_denied():
    assert client.get("/admin").status_code == 403


def test_allowed():
    response = client.get("/admin", headers={"X-Role": "admin"})
    assert response.status_code == 200
    assert response.json() == {"role": "admin"}


def test_reader_after_admin():
    assert client.get("/admin", headers={"X-Role": "admin"}).status_code == 200
    assert client.get("/admin", headers={"X-Role": "reader"}).status_code == 403


def test_empty_role():
    assert client.get("/admin", headers={"X-Role": ""}).status_code == 403


def test_query_parameter_does_not_grant_access():
    assert client.get("/admin?x_role=admin").status_code == 403


def test_route_obeys_dependency(monkeypatch):
    def deny():
        raise HTTPException(status_code=403)

    # FastAPI should invoke the dependency even for an otherwise valid request.
    assert hasattr(main, "require_admin"), "Объяви зависимость require_admin в main.py"
    monkeypatch.setitem(main.app.dependency_overrides, main.require_admin, deny)
    assert client.get("/admin", headers={"X-Role": "admin"}).status_code == 403
