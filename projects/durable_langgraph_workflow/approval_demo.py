"""Synthetic P8 example: dynamic approval without external side effects."""

import argparse
import json
from typing import Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from langsmith import tracing_context


class State(TypedDict, total=False):
    request: str
    draft: str
    approved: bool
    expired: bool
    result: str


def build_graph(trace: list[str], *, checkpointer=None):
    def prepare(state: State) -> State:
        trace.append("prepare")
        return {"draft": f"Учебное уведомление: {state['request']}"}

    def review(state: State) -> State:
        # This in-memory counter is for observation only, not a business action.
        trace.append("review.enter")
        decision = interrupt({"draft": state["draft"], "question": "Подтвердить?"})
        if decision == "expired":
            return {"expired": True}
        if type(decision) is not bool:
            raise ValueError("decision must be a boolean or the expiry signal")
        return {"approved": decision}

    def after_review(state: State) -> Literal["record", "decline", "__end__"]:
        if state.get("expired"):
            return END
        return "record" if state["approved"] else "decline"

    def record(state: State) -> State:
        trace.append("record")
        return {"result": state["draft"]}

    def decline(_state: State) -> State:
        trace.append("decline")
        return {"result": "Отклонено"}

    builder = StateGraph(State)
    builder.add_node("prepare", prepare)
    builder.add_node("review", review)
    builder.add_node("record", record)
    builder.add_node("decline", decline)
    builder.add_edge(START, "prepare")
    builder.add_edge("prepare", "review")
    builder.add_conditional_edges("review", after_review)
    builder.add_edge("record", END)
    builder.add_edge("decline", END)
    return builder.compile(checkpointer=InMemorySaver() if checkpointer is None else checkpointer)


def run_demo(approved: bool) -> dict:
    config = {"configurable": {"thread_id": "synthetic-review"}}
    trace: list[str] = []
    with tracing_context(enabled=False):
        graph = build_graph(trace)
        paused = graph.invoke({"request": "Перенести семинар"}, config, version="v2")
        before = trace.copy()
        resumed = graph.invoke(Command(resume=approved), config, version="v2")
    return {
        "prompt": paused.interrupts[0].value,
        "before_resume": before,
        "after_resume": trace,
        "result": resumed.value["result"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("decision", choices=("approve", "reject"))
    args = parser.parse_args()
    print(json.dumps(run_demo(args.decision == "approve"), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
