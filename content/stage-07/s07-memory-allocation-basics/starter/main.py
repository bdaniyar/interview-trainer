def batches(rows, size):
    raise NotImplementedError


if __name__ == "__main__":
    import sys
    import tracemalloc

    small = [bytearray(8)]
    tracemalloc.start()
    try:
        before, _ = tracemalloc.get_traced_memory()
        large = [bytearray(100_000)]
        current, peak = tracemalloc.get_traced_memory()
        print(sys.getsizeof(small) == sys.getsizeof(large))
        print(current - before >= 100_000)
        print(peak >= current)
    finally:
        tracemalloc.stop()

    try:
        print(list(batches(iter([1, 2, 3]), 2)))
    except NotImplementedError:
        print("Выгрузка порциями — допиши код выше и повтори Run.")
