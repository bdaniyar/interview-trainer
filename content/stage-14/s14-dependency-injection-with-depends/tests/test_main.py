from fastapi import Depends, FastAPI, HTTPException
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


def test_editor_denied():
    assert client.get("/admin", headers={"X-Role": "editor"}).status_code == 403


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


def test_require_admin_on_independent_route():
    assert hasattr(main, "require_admin"), "Объяви зависимость require_admin в main.py"
    probe = FastAPI()

    @probe.get("/probe", dependencies=[Depends(main.require_admin)])
    def guarded():
        return {"ok": True}

    with TestClient(probe) as other:
        assert other.get("/probe", headers={"X-Role": "admin"}).status_code == 200
        for role in (None, "", "reader", "editor"):
            headers = {} if role is None else {"X-Role": role}
            assert other.get("/probe", headers=headers).status_code == 403, (
                f"require_admin должна отклонить роль {role!r} до вызова обработчика"
            )
