import pytest

from main import transitions


@pytest.mark.parametrize("events,limit,expected", [
    (["note","booking","finish"],4,("completed","completed",3)),
    (["booking","note","propose"],3,("pending_approval","pending_approval",3)),
    (["note","propose"],4,("failed","invalid_transition",2)),
    (["booking","booking"],4,("exhausted","no_progress",2)),
    (["note","booking","finish"],2,("exhausted","step_budget",2)),
    (["note"],0,("exhausted","step_budget",0)),
    ([],0,("failed","no_terminal",0)),
    (["note"],4,("failed","no_terminal",1)),
])
def test_cases(events,limit,expected):
    assert transitions(events,limit) == expected


def test_no_advancing_past_a_terminal_decision():
    def events():
        yield from ("note","booking","propose")
        pytest.fail("no operation after approval is requested")
    assert transitions(events(),4)[0] == "pending_approval"


@pytest.mark.parametrize("limit", [True, -1, 5, 2.0])
def test_strict_limit(limit):
    with pytest.raises(ValueError):
        transitions([],limit)
