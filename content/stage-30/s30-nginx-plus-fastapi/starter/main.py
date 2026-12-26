from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

app = FastAPI()


@app.get("/rooms")
def rooms(request: Request, city: str):
    return {"city": city, "scheme": request.url.scheme}


if __name__ == "__main__":
    with TestClient(app) as client:
        for path in ["/rooms", "/api/rooms"]:
            response = client.get(path, params={"city": "Astana"})
            print(path, response.status_code, response.json().get("city"))
