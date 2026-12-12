"""Verify AI9.4 recovery after the caller exits without receiving a receipt."""
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys


EXERCISE = Path(__file__).resolve().parents[3] / "content/ai-stage-09/ai09-replay-idempotency/solution"
ENTRY = """
from pathlib import Path
import json
import os
import sys

from main import deliver
from provider import LocalProvider, OutcomeUnknown

phase, path = sys.argv[1:]
store = LocalProvider(Path(path), deduplicates=True, failures=["after"] if phase == "first" else [])
if phase == "first":
    print(json.dumps({"pid": os.getpid()}), flush=True)
    try:
        store("stable-notice:v1", "room 17")
    except OutcomeUnknown:
        os._exit(37)
    raise AssertionError("expected a lost acknowledgement")

result = deliver("stable-notice:v1", "room 17", store, supports_key=True)
print(json.dumps({"pid": os.getpid(), "effects": store.count(), "result": result}))
"""


def test_second_process_reuses_the_receipt_after_lost_ack(tmp_path):
    path = str(tmp_path / "effects.sqlite")
    env = {**os.environ, "PYTHONPATH": str(EXERCISE)}

    def launch(phase, exit_code):
        command = subprocess.run([sys.executable, "-c", ENTRY, phase, path], env=env,
                                 capture_output=True, text=True, timeout=15)
        assert command.returncode == exit_code, command.stderr
        return json.loads(command.stdout)

    first = launch("first", 37)
    with closing(sqlite3.connect(path)) as db:
        rows = db.execute("SELECT receipt, stable_key, payload FROM effects").fetchall()
    assert rows == [(1, "stable-notice:v1", "room 17")]

    second = launch("second", 0)
    assert first["pid"] != second["pid"]
    assert second["result"] == {"status": "sent", "receipt": rows[0][0]}
    assert second["effects"] == 1
