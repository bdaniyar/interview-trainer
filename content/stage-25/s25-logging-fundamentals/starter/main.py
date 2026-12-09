import logging
from io import StringIO

stream = StringIO()
handler = logging.StreamHandler(stream)
handler.setFormatter(logging.Formatter("%(levelname)s %(event)s request=%(request_id)s"))
log = logging.getLogger("booking_demo")
log.setLevel(logging.INFO)
log.addHandler(handler)
log.propagate = False

fields = {"request_id": "req-42"}
log.debug("Candidate selected", extra={**fields, "event": "retry_candidate"})
try:
    raise TimeoutError("provider timeout")
except TimeoutError:
    log.exception("Availability check failed", extra={**fields, "event": "availability_failed"})

output = stream.getvalue()
assert "DEBUG" not in output
assert "ERROR availability_failed request=req-42" in output
assert "TimeoutError: provider timeout" in output
print(output, end="")
