"""Run the synthetic P8 incident in isolated local processes."""

import argparse
import json
from pathlib import Path

from langsmith import tracing_context

from projects.booking_assistant.contracts import Principal

from .delivery_store import lab_lock
from .delivery_workflow import CRASH_CODES, PROVIDERS, DecisionUnavailable, DeliveryWorkflow
from .workflow import TOPICS, CheckpointUnavailable, LabUnavailable, ThreadUnavailable, open_lab


_ACTIVE = frozenset({"notes:read", "p8:review", "p8:deliver"})
_ACTORS = {
    "north-alice": Principal("north", "alice", _ACTIVE),
    "north-bob": Principal("north", "bob", _ACTIVE),
    "south-alice": Principal("south", "alice", _ACTIVE),
    "north-alice-revoked": Principal("north", "alice", frozenset()),
    "north-alice-no-review": Principal("north", "alice", _ACTIVE - {"p8:review"}),
    "north-alice-no-delivery": Principal("north", "alice", _ACTIVE - {"p8:deliver"}),
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("start", "approve", "decline", "resume", "inspect"):
        command = commands.add_parser(action)
        command.add_argument("database", type=Path)
        command.add_argument("--actor", choices=_ACTORS, required=True)
        if action == "start":
            command.add_argument("--new", action="store_true")
            command.add_argument("--topic", choices=TOPICS, default="schedule")
            command.add_argument("--provider", choices=PROVIDERS, default="dedup")
        else:
            command.add_argument("--thread-id", required=True)
        if action in ("approve", "decline"):
            command.add_argument("--revision", type=int, required=True)
            command.add_argument("--tick", type=int, default=100)
        if action in ("approve", "resume"):
            command.add_argument("--crash", choices=CRASH_CODES)
    args = parser.parse_args()
    path = args.database.resolve()

    try:
        with open_lab(path, create=getattr(args, "new", False)) as lab, lab_lock(path), tracing_context(enabled=False):
            result = DeliveryWorkflow(lab.connection).run(
                _ACTORS[args.actor], args.action, thread_id=getattr(args, "thread_id", None),
                topic=getattr(args, "topic", "schedule"), provider=getattr(args, "provider", "dedup"),
                revision=getattr(args, "revision", None), tick=getattr(args, "tick", 100),
                fault=getattr(args, "crash", None),
            )
    except (LabUnavailable, OSError):
        print(json.dumps({"error": "lab_unavailable"}))
        return 2
    except ThreadUnavailable:
        print(json.dumps({"error": "thread_unavailable"}))
        return 2
    except CheckpointUnavailable:
        print(json.dumps({"error": "checkpoint_unavailable"}))
        return 2
    except DecisionUnavailable:
        print(json.dumps({"error": "decision_unavailable"}))
        return 2

    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
