def batches(rows, size):
    if size <= 0:
        raise ValueError("invalid size")
    batch = []
    for row in rows:
        batch.append(row)
        if len(batch) == size:
            yield batch
            batch = []
    if batch:
        yield batch
