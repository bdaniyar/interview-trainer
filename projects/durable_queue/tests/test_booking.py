"""Stage 18. Synthetic bookings use only the disposable lab, never the queue API."""

import pytest
from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError


def nights(arrival: int, departure: int) -> tuple[int, ...]:
    if departure <= arrival:
        raise ValueError("checkout must follow check-in")
    return tuple(range(arrival, departure))


def test_nights():
    assert nights(3, 5) == (3, 4)
    assert nights(5, 6) == (5,)
    with pytest.raises(ValueError):
        nights(5, 5)


class Booking(BaseModel):
    room: int = Field(gt=0)
    # Day numbers within a synthetic 30-day month.
    arrival: int = Field(ge=1, le=30)
    departure: int = Field(ge=1, le=30)


def writer():
    raise RuntimeError("Supply a test writer before making requests")


def test_booking_api():
    app = FastAPI()

    @app.post("/bookings", status_code=201)
    def book(request: Booking, save=Depends(writer)):
        try:
            days = nights(request.arrival, request.departure)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        if not save(request.room, days):
            raise HTTPException(409, "room occupied")
        return {"room": request.room, "nights": len(days)}

    calls = []

    def fake_save(room, days):
        calls.append((room, days))
        return len(calls) == 1  # Only the first write succeeds in this scenario.

    app.dependency_overrides[writer] = lambda: fake_save
    data = {"room": 7, "arrival": 3, "departure": 5}
    try:
        with TestClient(app) as client:
            created = client.post("/bookings", json=data)
            assert created.status_code == 201
            assert created.json() == {"room": 7, "nights": 2}
            conflict = client.post("/bookings", json={**data, "arrival": 2})
            assert conflict.status_code == 409
            assert conflict.json() == {"detail": "room occupied"}
            for invalid in ({**data, "arrival": 5}, {"room": 7}):
                assert client.post("/bookings", json=invalid).status_code == 422
            assert calls == [(7, (3, 4)), (7, (2, 3, 4))]
    finally:
        app.dependency_overrides.pop(writer)


def save_nights(conn, room, days):
    try:
        with conn.begin():
            for day in days:
                conn.execute(
                    text("INSERT INTO booking_nights VALUES (:room, :day)"),
                    {"room": room, "day": day},
                )
    except IntegrityError as error:
        if error.orig.sqlstate != "23505":  # unique_violation
            raise
        return False
    return True


def test_booking_postgresql(env):
    store, admin = env
    with admin.begin() as conn:
        conn.execute(
            text(
                "CREATE TABLE booking_nights ("
                "room int, night int, PRIMARY KEY (room, night))"
            )
        )
        conn.execute(text("GRANT SELECT, INSERT ON booking_nights TO queueapp"))
    try:
        with store.engine.connect() as a, store.engine.connect() as b:
            assert save_nights(a, 7, nights(3, 5))
            assert not save_nights(b, 7, nights(2, 5))
            rows = a.execute(text("SELECT * FROM booking_nights ORDER BY night")).all()
            assert rows == [(7, 3), (7, 4)]  # No partial booking of night 2.
            assert save_nights(b, 7, nights(5, 6))
            assert save_nights(b, 8, nights(3, 5))
    finally:
        with admin.begin() as conn:
            conn.execute(text("DROP TABLE booking_nights"))
