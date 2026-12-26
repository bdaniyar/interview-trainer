def meter():
    total = 0
    while True:
        size = yield total
        if size is None:
            return total
        if size < 0:
            raise ValueError("negative size")
        total += size
