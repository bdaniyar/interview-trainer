import asyncio

import pytest

from projects.booking_assistant.bookings import BookingRepository, Tools
from projects.booking_assistant.contracts import Principal
from tools.langchain_verify.booking_tools import for_booking_request


def invoke(tool, args):
    return asyncio.run(tool.ainvoke(args))


def make(subject="alice", tenant="north", scopes=frozenset({"booking:read"})):
    repo = BookingRepository()
    service = Tools(repo)
    return repo, service, for_booking_request(service, Principal(tenant, subject, scopes))


def test_real_tools_delegate_and_do_not_expose_identity_input():
    repo, service, (get_booking, list_bookings) = make()
    assert get_booking.args_schema.model_json_schema()["additionalProperties"] is False
    assert set(get_booking.args) == {"booking_id"}
    assert list_bookings.args == {}
    one = invoke(get_booking, {"booking_id": 42})
    assert one["bookings"] == [{"booking_id": 42, "status": "confirmed"}]
    many = invoke(list_bookings, {})
    assert [b["booking_id"] for b in many["bookings"]] == [42, 43]
    assert "INTERNAL" not in str(one) + str(many)
    assert service.invocations == ["get_booking", "list_my_bookings"]
    assert repo.reads == [(("north", "alice"), n) for n in (42, 42, 43)]
    assert not repo.writes


@pytest.mark.parametrize("args", [
    {"booking_id": "42"}, {"booking_id": True}, {"booking_id": 42.0},
    {"booking_id": 0}, {"booking_id": 2 ** 31}, {}, {"booking_id": 42, "subject": "bob"},
    {"booking_id": 42, "tenant": "south"}, {"booking_id": 42, "scopes": ["booking:read"]},
])
def test_framework_does_not_coerce_or_drop_untrusted_fields(args):
    repo, service, (get_booking, _) = make()
    assert invoke(get_booking, args) == "invalid_arguments"
    assert not service.invocations and not repo.reads and not repo.writes


@pytest.mark.parametrize("number,tenant,scopes", [
    (44, "north", {"booking:read"}), (45, "north", {"booking:read"}),
    (46, "north", {"booking:read"}), (999, "north", {"booking:read"}), (42, "north", set()),
    (42, "south", {"booking:read"}),
])
def test_denied_before_protected_payload_read(number, tenant, scopes):
    repo, service, (get_booking, _) = make(tenant=tenant, scopes=frozenset(scopes))
    assert invoke(get_booking, {"booking_id": number})["outcome"] == "unavailable"
    assert service.invocations == ["get_booking"]
    assert not repo.reads and not repo.writes


def test_simultaneous_requests_keep_immutable_authorized_context():
    async def check():
        repo = BookingRepository()
        service = Tools(repo)
        alice, _ = for_booking_request(service, Principal("north", "alice", frozenset({"booking:read"})))
        bob, _ = for_booking_request(service, Principal("north", "bob", frozenset({"booking:read"})))
        outcomes = await asyncio.gather(alice.ainvoke({"booking_id": 44}), bob.ainvoke({"booking_id": 44}))
        assert [r["outcome"] for r in outcomes] == ["unavailable", "ok"]
        assert repo.reads == [(("north", "bob"), 44)]
        assert not repo.writes
    asyncio.run(check())
