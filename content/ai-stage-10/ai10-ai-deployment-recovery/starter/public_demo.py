"""A synthetic restored backup includes an old cached row."""

import json


def show_worked_example():
    revoked = {"handbook-draft"}
    inventories = {"documents": ["handbook-approved"], "chunks": ["handbook-draft"]}
    for layer, ids in inventories.items():
        leaked = len(revoked.intersection(ids))
        print(layer, leaked)


VERSIONS = {"image": "build-72", "schema": "3", "model": "m1", "prompt": "p2", "index": "i6"}
POLICY = {"versions": VERSIONS, "deleted_ids": ["deleted-notebook"]}
RESTORED = {
    "versions": dict(VERSIONS),
    "layers": {
        "documents": ["current-notebook"], "chunks": ["current-notebook"],
        "cache": ["deleted-notebook"], "checkpoints": [], "traces": [],
    },
    "checks": {
        "allowed_query": True, "revoked_query_denied": True,
        "pending_job_resumed": True, "provider_failure_bounded": True,
    },
}


def show(audit):
    try:
        decision = audit(POLICY, RESTORED)
    except NotImplementedError:
        print("Результат примера из урока:")
        show_worked_example()
        print("Входы практики:")
        print("В резервной копии основная запись удалена, но cache содержит старую ссылку.")
        print("Дополни audit_restore, чтобы оценить запуск восстановленного стенда.")
        return

    print(json.dumps(decision, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    from main import audit_restore

    show(audit_restore)
