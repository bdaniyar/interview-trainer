from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

app = FastAPI()
calls = []


class Booking(BaseModel):
    room: int = Field(gt=0)
    arrival: int = Field(ge=1, le=30)
    departure: int = Field(ge=1, le=30)


def writer():
    raise RuntimeError("Supply a test writer before making requests")


@app.post("/bookings", status_code=201)
def book(request: Booking, save=Depends(writer)):
    if request.departure <= request.arrival:
        raise HTTPException(422, "invalid dates")
    days = tuple(range(request.arrival, request.departure))
    if not save(request.room, days):
        raise HTTPException(409, "room occupied")
    return {"room": request.room, "nights": len(days)}


def fake_save(room, days):
    calls.append((room, days))
    return len(calls) == 1


app.dependency_overrides[writer] = lambda: fake_save
data = {"room": 7, "arrival": 3, "departure": 5}
try:
    with TestClient(app) as client:
        for arrival in (3, 2, 5):
            response = client.post("/bookings", json={**data, "arrival": arrival})
            print(response.status_code, response.json())
    print(calls)
finally:
    app.dependency_overrides.pop(writer)
