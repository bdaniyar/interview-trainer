def collect(pool, worker, items):
    pending = [pool.submit(worker, item) for item in items]
    return [future.result() for future in pending]
