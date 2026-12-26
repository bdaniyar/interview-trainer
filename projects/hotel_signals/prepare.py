"""Fetch the single pinned Hotel Booking router. Never import project settings."""
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

revision = "47f1feb83d0c0d183c24c3fb9d1939c8188daf27"
url = (
    f"https://raw.githubusercontent.com/bdaniyar/hotel-booking-api/{revision}/"
    "fastapi_tasks_db/databasework/prometheus/router.py"
)
with urlopen(url, timeout=20) as response:
    source = response.read()
if sha256(source).hexdigest() != "2fe9bc790bce03e318035705e5af137ec8f91c355ec5f8a81f7d3c5fe6368e31":
    raise SystemExit("Unexpected router.py digest")
Path(__file__).with_name("hotel_router.py").write_bytes(source)
