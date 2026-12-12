def cache_key(request):
    return []


class QuotaLedger:
    def __init__(self, budget):
        self.remaining = budget

    def reserve(self, request_id, units):
        return "not_implemented"

    def settle(self, request_id, used):
        return "not_implemented"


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
