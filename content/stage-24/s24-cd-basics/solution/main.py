def rollout(candidate, tested, approved, health, can_revert):
    if not candidate or candidate != tested or not approved:
        return "hold"
    if health is None:
        return "wait"
    if health:
        return "expand"
    return "rollback" if can_revert else "pause"
