from fastapi import FastAPI, Header, HTTPException, Response
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field, StrictInt


class Booking(BaseModel):
    room_id: StrictInt = Field(ge=1)


class Conflict(Exception):
    pass


# Одно место и последовательные запросы в памяти.
available = {7: 1}
bookings = {}


def reserve_one(room):
    if available.get(room, 0) == 0:
        raise Conflict("no availability")
    available[room] -= 1


def place(key, room):
    if key in bookings:
        if bookings[key] != room:
            raise Conflict("key reused for another room")
        return False
    reserve_one(room)
    bookings[key] = room
    return True


app = FastAPI()


@app.post("/bookings")
def book(body: Booking, response: Response, key: str = Header(alias="Idempotency-Key")):
    try:
        created = place(key, body.room_id)
    except Conflict as error:
        raise HTTPException(409, str(error)) from error
    response.status_code = 201 if created else 200
    return {"room_id": body.room_id}


requests = [("A", "7"), ("A", 7), ("A", 7), ("B", 7)]
with TestClient(app) as client:
    for key, room in requests:
        result = client.post(
            "/bookings", headers={"Idempotency-Key": key}, json={"room_id": room}
        )
        print(result.status_code, available[7], len(bookings))
