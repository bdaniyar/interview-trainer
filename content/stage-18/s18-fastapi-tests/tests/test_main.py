from contextlib import asynccontextmanager

import pytest
from fastapi import Depends, FastAPI, Header, HTTPException
from main import verify_orders


def exercise(defect=None, *, existing=True):
    events = []

    @asynccontextmanager
    async def lifespan(app):
        events.append("start")
        try:
            yield
        finally:
            events.append("stop")

    app = FastAPI(lifespan=lifespan)

    def writer():
        raise RuntimeError("unexpected storage access")

    def previous():
        raise RuntimeError("previous override was not replaced")

    def unrelated():
        pass

    app.dependency_overrides[unrelated] = unrelated
    if existing:
        app.dependency_overrides[writer] = previous
    initial = app.dependency_overrides.copy()

    @app.post("/orders", status_code=200 if defect == "status" else 201)
    def create(body: dict, save=Depends(writer), x_role: str | None = Header(None)):
        key = body["item_id"]
        events.append((key, x_role))
        if x_role != "editor":
            if defect == "unauthorized_write":
                save(key)
            raise HTTPException(401 if defect == "denied" else 403)
        if key <= 0:
            if defect == "invalid_write":
                save(key)
            raise HTTPException(400 if defect == "invalid" else 422)
        if defect != "omitted":
            save(key)
        if defect == "duplicate":
            save(key)
        return {"created": key + 1 if defect == "body" else key}

    try:
        if defect is None:
            verify_orders(app, writer)
            assert events == ["start", (7, "editor"), (0, "editor"), (8, None), "stop"]
        else:
            with pytest.raises(AssertionError):
                verify_orders(app, writer)
    finally:
        assert app.dependency_overrides == initial


def test_correct_route_and_restore_override():
    exercise()
    exercise(existing=False)


def test_detect_bad_response():
    for defect in ("status", "body", "invalid", "denied"):
        exercise(defect)


def test_detect_missing_or_duplicate_write():
    exercise("omitted")
    exercise("duplicate")


def test_detect_write_on_rejection():
    exercise("invalid_write")
    exercise("unauthorized_write", existing=False)
