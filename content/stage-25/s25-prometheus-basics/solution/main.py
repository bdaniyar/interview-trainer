def buckets(samples_ms, bounds_ms):
    counts = [sum(value <= bound for value in samples_ms) for bound in bounds_ms]
    return counts + [len(samples_ms)]
