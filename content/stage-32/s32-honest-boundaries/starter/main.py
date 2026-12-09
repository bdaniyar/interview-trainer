def local_effects(events: list[str]) -> tuple[int, list[str]]:
    seen = set()
    applied = []
    for event_id in events:
        if event_id not in seen:
            seen.add(event_id)
            applied.append(event_id)
    return len(events), applied

attempts, effects = local_effects(["notice-1", "notice-1", "notice-2"])
assert attempts == 3
assert effects == ["notice-1", "notice-2"]
print(f"Доставок {attempts}, эффектов {len(effects)} в модели одного процесса")
