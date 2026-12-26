from contextlib import asynccontextmanager
import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient

@asynccontextmanager
async def lifespan(app):
    async with httpx.AsyncClient() as client:
        app.state.http = client
        yield

app = FastAPI(lifespan=lifespan)

@app.get("/ready")
def ready():
    return {"open": not app.state.http.is_closed}

with TestClient(app) as client:
    print(client.get("/ready").json())
print(app.state.http.is_closed)
