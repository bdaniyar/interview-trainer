from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from main import QuotaLedger, cache_key


SCOPE = {
    "tenant": "north", "principal": "mira", "acl_revision": 7, "model_version": "m2",
    "prompt_version": "p9", "index_version": "i5", "query": "Когда занятие?",
    "params": {"language": "ru", "filters": {"level": 2, "type": "notes"}},
}


@pytest.mark.parametrize(
    ("field", "replacement"),
    [
        ("tenant", "south"), ("principal", "bela"), ("acl_revision", 8), ("model_version", "m3"),
        ("prompt_version", "p10"), ("index_version", "i6"), ("query", "Когда занятие? "),
        ("params", {"language": "ru", "filters": {"level": 3, "type": "notes"}}),
    ],
    ids=("tenant", "principal", "acl-revision", "model", "prompt", "index", "query", "params"),
)
def test_cache_key_changes_with_scope(field, replacement):
    assert cache_key(SCOPE) != cache_key(SCOPE | {field: replacement})


def test_cache_key_ignores_object_order_and_extra_fields():
    baseline = cache_key(SCOPE)
    reordered = {
        "filters": {"type": "notes", "level": 2},
        "language": "ru",
    }
    assert cache_key(SCOPE | {"params": reordered, "trace_id": "new"}) == baseline
    hash(baseline)


def test_reserve_then_refund_unused_part_and_deduplicate():
    ledger = QuotaLedger(12)
    assert ledger.reserve("r1", 10) == "reserved"
    assert ledger.remaining == 2
    assert ledger.reserve("r1", 10) == "duplicate"
    assert ledger.settle("r1", 6) == "settled"
    assert ledger.settle("r1", 6) == "duplicate"
    assert ledger.reserve("r1", 10) == "duplicate"
    assert ledger.remaining == 6


def test_timeout_holds_reservation_until_usage_is_known():
    ledger = QuotaLedger(7)
    assert ledger.reserve("r1", 5) == "reserved"
    assert ledger.settle("r1", None) == "pending_reconciliation"
    assert ledger.settle("r1", None) == "pending_reconciliation"
    assert ledger.reserve("r2", 3) == "denied"
    assert ledger.remaining == 2
    assert ledger.settle("r1", 2) == "settled"
    assert ledger.reserve("r2", 3) == "reserved"
    assert ledger.remaining == 2


def test_invalid_and_conflicting_settlements_keep_balance():
    ledger = QuotaLedger(5)
    assert ledger.reserve("r1", 5) == "reserved"
    assert ledger.reserve("r1", 4) == "conflict"
    assert ledger.settle("r1", 6) == "invalid_usage"
    assert ledger.settle("r1", -1) == "invalid_usage"
    assert ledger.remaining == 0
    assert ledger.settle("r1", 1) == "settled"
    assert ledger.settle("r1", 2) == "conflict"
    assert ledger.settle("r1", None) == "conflict"
    assert ledger.remaining == 4


def test_settle_unknown_request_changes_nothing():
    ledger = QuotaLedger(4)
    assert ledger.settle("not-found", 1) == "unknown_request"
    assert ledger.remaining == 4


def test_two_concurrent_requests_share_the_last_slot():
    ledger = QuotaLedger(1)
    start = Barrier(2, timeout=5)

    def reserve(request_id):
        start.wait()
        return ledger.reserve(request_id, 1)

    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses = list(pool.map(reserve, ("left", "right")))

    assert sorted(statuses) == ["denied", "reserved"]
    assert ledger.remaining == 0


def test_ledgers_for_separate_tenants_have_separate_reservations():
    north = QuotaLedger(2)
    south = QuotaLedger(3)
    assert north.reserve("same", 2) == "reserved"
    assert south.reserve("same", 2) == "reserved"
    assert north.remaining == 0 and south.remaining == 1
