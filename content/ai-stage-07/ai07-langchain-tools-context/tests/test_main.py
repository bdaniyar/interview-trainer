import asyncio

import pytest

from main import get_summary


@pytest.mark.parametrize("args", [{}, {"booking_id":"7"}, {"booking_id":True}, {"booking_id":7.0},
                                  {"booking_id":0}, {"booking_id":2**31}, {"booking_id":7, "tenant":"north"}])
def test_invalid_arguments_are_not_coerced(args):
    async def read(n):
        pytest.fail("invalid input must not read")
    assert asyncio.run(get_summary(("north","alice",{"booking:read"}), args, {}, read)) == ("invalid_arguments", None)


@pytest.mark.parametrize("policy,actor", [
    (None, ("north","alice",{"booking:read"})),
    (("south","alice",False), ("north","alice",{"booking:read"})),
    (("north","bob",False), ("north","alice",{"booking:read"})),
    (("north","alice",True), ("north","alice",{"booking:read"})),
    (("north","alice",False), ("north","alice",set())),
])
def test_no_read_if_not_permitted(policy, actor):
    async def read(n):
        pytest.fail("denied input must not read")
    values = {} if policy is None else {19: policy}
    assert asyncio.run(get_summary(actor, {"booking_id":19}, values, read)) == ("unavailable", None)


def test_real_read_invoked_once_for_correct_id():
    seen = []
    async def read(n):
        seen.append(n)
        return "pending"
    assert asyncio.run(get_summary(("north","alice",{"booking:read"}), {"booking_id":15},
                       {15:("north","alice",False), 7:("north","alice",False)}, read)) == ("ok","pending")
    assert seen == [15]
