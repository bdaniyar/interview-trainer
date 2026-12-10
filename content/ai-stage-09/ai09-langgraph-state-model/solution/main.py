"""Deterministic local model of a state graph, without an external runtime."""

from typing import Literal, TypedDict


class Evidence(TypedDict):
    text: str
    source: str


Route = Literal["answer", "abstain"]


class State(TypedDict):
    topic: str
    evidence: Evidence | None
    route: Route | None
    result: str | None
    events: list[str]


class Update(TypedDict, total=False):
    topic: str
    evidence: Evidence | None
    route: Route
    result: str | None
    events: list[str]


def merge_events(previous: list[str], update: list[str]) -> list[str]:
    return previous + update


def _apply_update(state: State, update: Update) -> State:
    next_state = state.copy()
    next_state.update(update)
    next_state["events"] = merge_events(state["events"], update.get("events", []))
    return next_state


def _intake(topic: str) -> Update:
    if not isinstance(topic, str) or not topic.strip():
        raise ValueError("topic must be a non-empty string")
    return {"topic": topic.strip(), "events": ["intake"]}


def _retrieve(topic: str, records: dict[str, dict[str, str]]) -> Update:
    if topic not in records:
        return {"evidence": None, "events": ["retrieve"]}

    record = records[topic]
    if not isinstance(record, dict):
        raise ValueError("evidence must be a record")
    text, source = record.get("text"), record.get("source")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("evidence requires non-empty text")
    if not isinstance(source, str) or not source.strip():
        raise ValueError("evidence requires a non-empty source")
    return {"evidence": {"text": text, "source": source}, "events": ["retrieve"]}


def _answer(evidence: Evidence) -> Update:
    return {"route": "answer", "result": evidence["text"], "events": ["answer"]}


def _abstain() -> Update:
    return {"route": "abstain", "result": None, "events": ["abstain"]}


def run_policy_graph(topic: str, records: dict[str, dict[str, str]]) -> State:
    if not isinstance(records, dict):
        raise ValueError("records must be a dictionary")

    state: State = {"topic": "", "evidence": None, "route": None, "result": None, "events": []}
    state = _apply_update(state, _intake(topic))
    state = _apply_update(state, _retrieve(state["topic"], records))
    evidence = state["evidence"]
    terminal = _answer(evidence) if evidence is not None else _abstain()
    return _apply_update(state, terminal)


if __name__ == "__main__":
    import json

    hotel = {"check-in": {"text": "Заезд с 15:00.", "source": "hotel-handbook#arrival"}}
    for request in ("check-in", "parking"):
        print(json.dumps(run_policy_graph(request, hotel), ensure_ascii=False))
