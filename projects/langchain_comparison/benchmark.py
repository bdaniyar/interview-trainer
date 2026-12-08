"""Local P3 comparison, including construction of the framework graph per call."""
import asyncio
import json
import platform
import statistics
import time
from importlib.metadata import version
from pathlib import Path

from projects.booking_assistant.contracts import Principal
from projects.langchain_comparison.workflow import read_booking

ROOT = Path(__file__).resolve().parents[2]


def dep_names(path):
    return {row.split("==", 1)[0] for row in path.read_text().splitlines()
            if row and not row.startswith(("#", " ")) and "==" in row}


async def report(samples=60):
    actor = Principal("north", "alice", frozenset({"booking:read"}))
    modes = ("direct", "langchain")
    results = {mode: [] for mode in modes}
    for round_no in range(samples + 5):
        for mode in (modes if round_no % 2 == 0 else tuple(reversed(modes))):
            started = time.perf_counter()
            out = await read_booking(mode, actor, "get_booking", {"booking_id":42})
            elapsed = (time.perf_counter() - started) * 1000
            assert out.result.status == "ok" and out.result.bookings == ((42,"confirmed"),)
            if round_no >= 5:
                results[mode].append(elapsed)

    g = dep_names(ROOT / "tools/langchain_verify/requirements.txt")
    old = (dep_names(ROOT / "projects/booking_assistant/requirements.txt") |
           dep_names(ROOT / "projects/document_rag/requirements.txt"))
    return {
        "python": platform.python_version(), "platform": platform.system() + " " + platform.machine(),
        "langchain": version("langchain"), "warmups_per_path": 5,
        "package_counts": {"p3_p5_union": len(old), "isolated_gv": len(g),
                           "new_names_in_gv": len(g-old)},
        "ms": {mode: {"n":len(times), "p50":statistics.median(times),
                      "p95":statistics.quantiles(times,n=20,method="inclusive")[18]}
               for mode,times in results.items()},
    }


if __name__ == "__main__":
    print(json.dumps(asyncio.run(report()), indent=2))
