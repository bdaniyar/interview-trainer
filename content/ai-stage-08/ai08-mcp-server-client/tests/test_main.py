import asyncio

import pytest

from main import read_via_gateway


@pytest.mark.parametrize("caller,bound,name,args", [
    ("bob","alice","get_booking_summary",{"booking_id":42}),
    ("alice","alice","write",{}),
    ("alice","alice","get_booking_summary",{"booking_id":"42"}),
    ("alice","alice","get_booking_summary",{"booking_id":True}),
    ("alice","alice","get_booking_summary",{"booking_id":-4}),
    ("alice","alice","get_booking_summary",{"booking_id":1,"tenant":"south"}),
    ("alice","alice","search_notes",{"query":"  "}),
])
def test_no_call_on_bad_shape(caller,bound,name,args):
    async def send(*args):
        pytest.fail("wrong request should not hit transport")
    assert asyncio.run(read_via_gateway(caller,bound,name,args,send)) == ("unavailable","")


def test_read_success_preserves_inputs_and_reply():
    seen = []
    async def send(name,args):
        seen.append((name,args))
        return {"outcome":"ok","value":"Сәлем"}
    result = asyncio.run(read_via_gateway("alice","alice","search_notes",{"query":"policy"},send))
    assert result == ("ok","Сәлем") and seen == [("search_notes",{"query":"policy"})]


@pytest.mark.parametrize("reply", [None, {}, {"outcome":"unavailable","value":"hidden"}, {"outcome":"ok","value":14}])
def test_no_payload_on_error(reply):
    async def send(*args):
        return reply
    assert asyncio.run(read_via_gateway("a","a","get_booking_summary",{"booking_id":2},send)) == ("unavailable","")


def test_transport_error_is_safe_and_cancel_propagates():
    async def dropped(*args):
        raise RuntimeError("private")
    async def cancelled(*args):
        raise asyncio.CancelledError
    assert asyncio.run(read_via_gateway("a","a","get_booking_summary",{"booking_id":2},dropped)) == ("unavailable","")
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(read_via_gateway("a","a","get_booking_summary",{"booking_id":2},cancelled))
