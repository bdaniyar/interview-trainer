"""Local CLI for the synthetic checkpointer lab."""

import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path

from projects.booking_assistant.contracts import Principal

from .workflow import (
    TOPICS,
    CheckpointUnavailable,
    LabUnavailable,
    ThreadUnavailable,
    open_lab,
    read_fixture,
)


_ACTIVE = frozenset({"notes:read"})
_ACTORS = {
    "north-alice": Principal("north", "alice", _ACTIVE),
    "north-bob": Principal("north", "bob", _ACTIVE),
    "south-alice": Principal("south", "alice", _ACTIVE),
    "north-alice-revoked": Principal("north", "alice", frozenset()),
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("start")
    resume = commands.add_parser("resume")
    for command in (start, resume):
        command.add_argument("database", type=Path)
        command.add_argument("--actor", choices=_ACTORS, required=True)
    start.add_argument("--new", action="store_true", help="Create a new dedicated database")
    start.add_argument("--topic", choices=TOPICS, required=True)
    resume.add_argument("--thread-id", required=True)
    args = parser.parse_args()
    actor = _ACTORS[args.actor]

    read_calls = 0

    def observe_read(principal: Principal, topic: str):
        nonlocal read_calls
        read_calls += 1
        return read_fixture(principal, topic)

    try:
        with open_lab(
            args.database, create=args.command == "start" and args.new, read_note=observe_read
        ) as workflow:
            if args.command == "start":
                result = workflow.start(actor, args.topic)
            else:
                result = workflow.resume(actor, args.thread_id)
    except LabUnavailable:
        print(json.dumps({"error": "lab_unavailable"}))
        return 2
    except ThreadUnavailable:
        print(json.dumps({"error": "thread_unavailable"}))
        return 2
    except CheckpointUnavailable:
        print(json.dumps({"error": "checkpoint_unavailable"}))
        return 2

    print(json.dumps(asdict(result) | {"read_calls": read_calls, "pid": os.getpid()}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
