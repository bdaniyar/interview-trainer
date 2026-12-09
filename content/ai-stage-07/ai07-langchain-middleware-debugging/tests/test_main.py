import pytest

from main import budget_trace


def test_exact_boundaries_and_cumulative_size():
    events = [("model",0),("tool",2),("tool",3),("model",0)]
    assert budget_trace(events,2,2,5) == ("completed", ("model","tool","tool","model"))
    assert budget_trace(events,2,2,4) == ("output_budget", ("model","tool","tool"))
    assert budget_trace(events,2,1,1) == ("output_budget", ("model","tool"))
    assert budget_trace(events,2,1,2) == ("call_budget", ("model","tool"))


def test_no_start_after_exhaustion_and_no_eager_iteration():
    def steps():
        yield ("model",0)
        yield ("model",0)
        pytest.fail("must stop without asking for more events")
    assert budget_trace(steps(),1,3,5) == ("step_budget", ("model",))
    assert budget_trace([("tool",0)],1,0,5) == ("call_budget", ())


def test_zero_size_is_allowed_and_empty_sequence_is_success():
    assert budget_trace([("tool",0)],0,1,0) == ("completed", ("tool",))
    assert budget_trace([],0,0,0) == ("completed", ())


@pytest.mark.parametrize("entry", [("wrong",0), ("model",1), ("tool",-1), ("tool",True), ("tool",1.5)])
def test_invalid_event_is_not_started(entry):
    with pytest.raises(ValueError):
        budget_trace([entry],3,3,3)


@pytest.mark.parametrize("limits", [(True,0,0), (1,0,-1), (2,1.0,0)])
def test_invalid_limits_even_with_no_events(limits):
    with pytest.raises(ValueError):
        budget_trace([], *limits)
