def unreachable(links, roots):
    pending = list(roots)
    seen = set()
    while pending:
        current = pending.pop()
        if current not in seen:
            seen.add(current)
            pending.extend(links[current])
    return set(links) - seen
