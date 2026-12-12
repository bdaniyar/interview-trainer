import pytest

from langgraph.types import Command
from langsmith import tracing_context

from projects.durable_langgraph_workflow.approval_demo import build_graph, run_demo


@pytest.mark.parametrize(("approved", "last_step"), [(True, "record"), (False, "decline")])
def test_resume_reenters_only_the_paused_node(approved, last_step):
    result = run_demo(approved)
    assert result["prompt"]["draft"] == "Учебное уведомление: Перенести семинар"
    assert result["before_resume"] == ["prepare", "review.enter"]
    assert result["after_resume"] == ["prepare", "review.enter", "review.enter", last_step]
    expected = result["prompt"]["draft"] if approved else "Отклонено"
    assert result["result"] == expected


def test_a_truthy_string_cannot_approve():
    trace = []
    config = {"configurable": {"thread_id": "invalid-decision"}}
    with tracing_context(enabled=False):
        graph = build_graph(trace)
        graph.invoke({"request": "Синтетический пример"}, config, version="v2")
        with pytest.raises(ValueError, match="boolean"):
            graph.invoke(Command(resume="false"), config, version="v2")
    assert trace == ["prepare", "review.enter", "review.enter"]
