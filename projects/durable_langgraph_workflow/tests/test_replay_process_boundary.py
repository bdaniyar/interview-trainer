"""Run the synthetic provider and AI9.4 recovery in two Python processes."""
import json
import os
from pathlib import Path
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
    try:
        store("stable-notice:v1", "room 17")
    except OutcomeUnknown:
        result = {"status": "unknown"}
    else:
        raise AssertionError("expected a lost acknowledgement")
else:
    result = deliver("stable-notice:v1", "room 17", store, supports_key=True)
print(json.dumps({"pid": os.getpid(), "effects": store.count(), "result": result}))
"""


def test_second_process_reuses_the_receipt_after_lost_ack(tmp_path):
    path = str(tmp_path / "effects.sqlite")
    env = {**os.environ, "PYTHONPATH": str(EXERCISE)}

    def launch(phase):
        command = subprocess.run([sys.executable, "-c", ENTRY, phase, path], env=env,
                                 check=True, capture_output=True, text=True, timeout=15)
        return json.loads(command.stdout)

    first, second = launch("first"), launch("second")
    assert first["pid"] != second["pid"]
    assert first["result"] == {"status": "unknown"}
    assert second["result"] == {"status": "sent", "receipt": 1}
    assert first["effects"] == second["effects"] == 1
