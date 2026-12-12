from fastapi import FastAPI

app = FastAPI()

# Напиши require_admin и GET /admin здесь, до блока запуска.
# X-Role — учебный вход. В реальном API роль определяет сервер.

if __name__ == "__main__":
    from fastapi.testclient import TestClient

    with TestClient(app) as client:
        for role in (None, "reader", "admin"):
            headers = {} if role is None else {"X-Role": role}
            reply = client.get("/admin", headers=headers)
            print(role, reply.status_code)
            if reply.status_code == 200:
                print(reply.json())
