import pytest

from main import deliver
from provider import LocalProvider


@pytest.mark.parametrize(
    ("failures", "dedup", "expected", "count", "attempts"),
    [
        ([], False, "sent", 1, 1),
        (["before"], False, "sent", 1, 2),
        (["before", "before"], True, "not_sent", 0, 2),
        (["after"], True, "sent", 1, 2),
        (["after"], False, "reconcile", 1, 1),
        (["after", "after"], True, "reconcile", 1, 2),
        (["after", "before"], True, "reconcile", 1, 2),
    ],
)
def test_failure_windows(tmp_path, failures, dedup, expected, count, attempts):
    provider = LocalProvider(tmp_path / "effects.db", deduplicates=dedup, failures=failures)
    calls = []

    def send(key, payload):
        calls.append((key, payload))
        return provider(key, payload)

    result = deliver("notice-lab-7:v4", "Use room 21", send, supports_key=dedup)
    assert result == {"status": expected, "receipt": 1 if expected == "sent" else None}
    assert provider.count() == count
    assert calls == [("notice-lab-7:v4", "Use room 21")] * attempts


def test_reopen_store_replays_committed_receipt_and_rejects_new_payload(tmp_path):
    store = tmp_path / "effects.db"
    first = LocalProvider(store, deduplicates=True)
    wanted = deliver("mail-9:v2", "Use room 8", first, supports_key=True)
    later = LocalProvider(store, deduplicates=True)
    assert deliver("mail-9:v2", "Use room 8", later, supports_key=True) == wanted
    assert deliver("mail-9:v2", "Use room 6", later, supports_key=True) == {
        "status": "conflict", "receipt": None,
    }
    assert later.count() == 1
