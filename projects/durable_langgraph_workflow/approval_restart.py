"""Single-request, local P8 exercise; CLI actors are synthetic, not authentication."""

import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3

from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command
from langsmith import tracing_context

from .approval_demo import build_graph


MARKER = 0x50384133
THREAD = "seminar-approval"
VERSION = 2
REVIEWER = "mina"
EXPIRES_AT = 120


def run(db: Path, action: str, *, thread: str, operator: str, version: int, tick: int) -> dict:
    """Use one predefined proposal and logical clock, with no external effect."""
    observed = {"thread": THREAD, "version": VERSION, "pid": os.getpid(), "trace": []}
    if action != "start" and (thread, operator, version) != (THREAD, REVIEWER, VERSION):
        return {**observed, "status": "not_applied"}
    if action == "start":
        db.touch(mode=0o600, exist_ok=False)

    serializer = JsonPlusSerializer(allowed_json_modules=(), allowed_msgpack_modules=())
    with closing(sqlite3.connect(db.resolve().as_uri() + "?mode=rw", uri=True,
                                check_same_thread=False)) as connection, tracing_context(enabled=False):
        if action == "start":
            connection.execute(f"PRAGMA application_id = {MARKER}")
        marker, = connection.execute("PRAGMA application_id").fetchone()
        if marker != MARKER:
            raise ValueError("not a P8 approval lab database")

        trace = observed["trace"]
        graph = build_graph(trace, checkpointer=SqliteSaver(connection, serde=serializer))
        config = {"configurable": {"thread_id": THREAD}}
        if action == "start":
            output = graph.invoke({"request": "Перенести семинар"}, config, durability="sync", version="v2")
            return {**observed, "status": "paused", "prompt": output.interrupts[0].value}

        snapshot = graph.get_state(config)
        values = snapshot.values
        if not snapshot.next and values.get("expired"):
            return {**observed, "status": "expired"}
        if not snapshot.next and "result" in values:
            return {**observed, "status": "already_decided", "result": values["result"]}
        if snapshot.next != ("review",):
            return {**observed, "status": "not_applied"}
        decision = "expired" if tick >= EXPIRES_AT else action == "approve"
        output = graph.invoke(Command(resume=decision), config, durability="sync", version="v2")
        if output.value.get("expired"):
            return {**observed, "status": "expired"}
        return {**observed, "status": "approved" if output.value["approved"] else "rejected",
                "result": output.value["result"]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("start", "approve", "reject"))
    parser.add_argument("db", type=Path)
    parser.add_argument("--thread")
    parser.add_argument("--operator")
    parser.add_argument("--version", type=int)
    parser.add_argument("--tick", type=int, default=100, help="Synthetic clock; deadline 120")
    args = parser.parse_args()
    if args.action != "start" and None in (args.thread, args.operator, args.version):
        parser.error("resume requires --thread, --operator and --version")
    try:
        result = run(args.db, args.action, thread=args.thread, operator=args.operator,
                     version=args.version, tick=args.tick)
    except (OSError, sqlite3.Error, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
