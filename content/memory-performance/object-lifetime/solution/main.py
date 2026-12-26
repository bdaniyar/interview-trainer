def release(registry, key):
    if key not in registry:
        return 0
    target = registry[key]
    aliases = [name for name, obj in registry.items() if obj is target]
    for name in aliases:
        del registry[name]
    return len(aliases)
