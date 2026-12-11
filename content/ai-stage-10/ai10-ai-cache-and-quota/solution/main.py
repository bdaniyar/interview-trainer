import json
from threading import Lock


_SCOPE_FIELDS = (
    "tenant", "principal", "acl_revision", "model_version", "prompt_version",
    "index_version", "query",
)


def cache_key(request):
    params = json.dumps(request["params"], sort_keys=True, separators=(",", ":"), allow_nan=False)
    return (*(request[name] for name in _SCOPE_FIELDS), params)


class QuotaLedger:
    def __init__(self, budget):
        self._remaining = budget
        self._reservations = {}
        self._settled = {}
        self._lock = Lock()

    @property
    def remaining(self):
        with self._lock:
            return self._remaining

    def reserve(self, request_id, units):
        with self._lock:
            if request_id in self._reservations:
                return "duplicate" if self._reservations[request_id] == units else "conflict"
            if units > self._remaining:
                return "denied"
            self._reservations[request_id] = units
            self._remaining -= units
            return "reserved"

    def settle(self, request_id, used):
        with self._lock:
            if request_id not in self._reservations:
                return "unknown_request"
            if request_id in self._settled:
                return "duplicate" if self._settled[request_id] == used else "conflict"
            if used is None:
                return "pending_reconciliation"
            reserved = self._reservations[request_id]
            if not 0 <= used <= reserved:
                return "invalid_usage"
            self._settled[request_id] = used
            self._remaining += reserved - used
            return "settled"


if __name__ == "__main__":
    request = {
        "tenant": "north", "principal": "alice", "acl_revision": 2,
        "model_version": "m1", "prompt_version": "p3", "index_version": "i7",
        "query": "Когда семинар?", "params": {"language": "ru"},
    }
    print("Ключ сохранился после смены ACL:", cache_key(request) == cache_key(request | {"acl_revision": 3}))

    quota = QuotaLedger(5)
    print(quota.reserve("ask-1", 4))
    print(quota.settle("ask-1", None))
    print(quota.reserve("ask-2", 2))
    print(quota.settle("ask-1", 2))
    print("Остаток:", quota.remaining)
