"""Make an offline, fail-closed decision about a synthetic restore."""

VERSION_FIELDS = ("image", "schema", "model", "prompt", "index")
LAYERS = ("documents", "chunks", "cache", "checkpoints", "traces")
CHECKS = ("allowed_query", "revoked_query_denied", "pending_job_resumed", "provider_failure_bounded")


def audit_restore(policy, restored):
    if not isinstance(policy, dict) or not isinstance(policy.get("versions"), dict):
        raise ValueError("restore policy needs pinned versions")
    versions = policy["versions"]
    if any(not isinstance(versions.get(name), str) or not versions[name].strip() for name in VERSION_FIELDS):
        raise ValueError("invalid pinned version")
    deleted = policy.get("deleted_ids")
    if not isinstance(deleted, list) or any(not isinstance(doc, str) or not doc for doc in deleted):
        raise ValueError("invalid deletion inventory")
    removed = set(deleted)

    observed = restored if isinstance(restored, dict) else {}
    restored_versions = observed.get("versions")
    layers = observed.get("layers")
    checks = observed.get("checks")
    version_mismatches = [
        name for name in VERSION_FIELDS
        if not isinstance(restored_versions, dict) or restored_versions.get(name) != versions[name]
    ]

    incomplete_layers = []
    stale_layers = {}
    for name in LAYERS:
        documents = layers.get(name) if isinstance(layers, dict) else None
        if not isinstance(documents, list) or any(not isinstance(doc, str) or not doc for doc in documents):
            incomplete_layers.append(name)
            continue
        overlaps = removed.intersection(documents)
        if overlaps:
            stale_layers[name] = len(overlaps)

    failed_checks = [
        name for name in CHECKS if not isinstance(checks, dict) or checks.get(name) is not True
    ]

    if version_mismatches or incomplete_layers or stale_layers or failed_checks:
        status = "blocked"
    else:
        status = "ready"
    return {
        "status": status,
        "version_mismatches": version_mismatches,
        "incomplete_layers": incomplete_layers,
        "stale_layers": stale_layers,
        "failed_checks": failed_checks,
    }


if __name__ == "__main__":
    from public_demo import show

    show(audit_restore)
