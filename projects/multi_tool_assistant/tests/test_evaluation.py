import asyncio
from dataclasses import replace

from projects.booking_assistant.bookings import BookingRepository
from projects.multi_tool_assistant.evaluate import FIXTURES, evaluate, score
from projects.multi_tool_assistant.mcp_transport import DEMO
from projects.multi_tool_assistant.workflow import SyntheticReads, execute


def test_frozen_end_to_end_and_deterministic_fields_repeat():
    first = asyncio.run(evaluate())["deterministic"]
    assert first["cases"] == first["passed"] == 20 and first["hard_failures"] == 0
    assert asyncio.run(evaluate())["deterministic"] == first


def test_oracle_rejects_no_op_excess_steps_auth_bypass_and_unapproved_effect():
    case = next(c for c in FIXTURES if c.name == "booking")
    actor = DEMO[case.actor]
    repo = BookingRepository()
    result = asyncio.run(execute(case.request,actor,SyntheticReads(repo)))
    obs = [("get_booking_summary","ok")]
    assert all(score(case,result,obs,repo,0).values())
    assert not score(case,result,obs,BookingRepository(),0)["invocation"]
    assert not score(case,replace(result,steps=10),obs,repo,0)["bounded"]
    assert not score(case,result,obs,repo,1)["effects"]  # self-approved or unexpected write
    repo.reads.append((actor.owner,44))
    assert not score(case,result,obs,repo,0)["authorization"]
