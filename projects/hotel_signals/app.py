"""A single upstream route and a local Sentry envelope receiver, synthetic data only."""
import gzip

from fastapi import FastAPI, Request
from prometheus_client import Counter
from prometheus_fastapi_instrumentator import Instrumentator, metrics
import sentry_sdk
from sentry_sdk.envelope import Envelope
from starlette.responses import JSONResponse

import hotel_router

# Import neither main.py nor configuration from Hotel Booking.
hotel_router.random = lambda: 0.75  # select the ZeroDivisionError branch
route, = [r for r in hotel_router.router.routes if r.endpoint is hotel_router.get_error]
app = FastAPI()
app.router.routes.append(route)

sentry_sdk.init(
    dsn="http://local@127.0.0.1:8000/1",
    http_proxy="",
    default_integrations=False,
    auto_enabling_integrations=False,
    include_local_variables=False,
    include_source_context=False,
    release="hotel@47f1feb8-lab",
    environment="lab",
)
events = []


@app.post("/api/1/envelope/")
async def receive(request: Request):
    body = await request.body()
    if request.headers.get("content-encoding") == "gzip":
        body = gzip.decompress(body)
    event = Envelope.deserialize(body).get_event()
    if event:
        error = event["exception"]["values"][-1]
        frame = error["stacktrace"]["frames"][-1]
        events.append({
            "id": event["event_id"],
            "time": event["timestamp"],
            "release": event["release"],
            "handler": event["transaction"],
            "type": error["type"],
            "function": frame["function"],
        })
    return {"ok": True}


@app.get("/events")
async def read_events():
    return events


@app.exception_handler(ZeroDivisionError)
async def capture(request: Request, error: ZeroDivisionError):
    with sentry_sdk.isolation_scope() as scope:
        scope.set_transaction_name(request.scope["route"].path)
        sentry_sdk.capture_exception(error)
    return JSONResponse(status_code=500, content={"error": "controlled failure"})


# Seed an empty time series so the very first 500 has an observable baseline.
counter = Counter("http_requests_total", "HTTP requests", ["handler", "method", "status"])
counter.labels(route.path, "GET", "500")


def count(info: metrics.Info):
    counter.labels(info.modified_handler, info.request.method, info.modified_status).inc()


Instrumentator(
    should_group_status_codes=False,
    excluded_handlers=["/metrics", "/events", "/api/1/envelope/"],
).add(count).instrument(app).expose(app)
