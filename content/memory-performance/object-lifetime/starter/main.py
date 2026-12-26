def release(registry, key):
    raise NotImplementedError


if __name__ == "__main__":
    import weakref

    class Report:
        pass

    report = Report()
    recent = [report]
    watch = weakref.ref(report)
    del report
    print(watch() is not None)
    recent.clear()
    print(watch() is not None)

    try:
        buf = [1]
        registry = {"a": buf, "b": [1], "c": buf}
        print(release(registry, "a"), registry)
    except NotImplementedError:
        print("Освобождение буфера — допиши код выше и повтори Run.")
