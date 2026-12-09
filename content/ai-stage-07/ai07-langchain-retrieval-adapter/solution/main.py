def resolve_handles(handles, supplied, current):
    if (not isinstance(handles, (list, tuple)) or not handles or len(handles) > 12
            or any(type(i) is not int or not 0 <= i < len(supplied) for i in handles)
            or len(set(handles)) != len(handles)):
        return ("invalid", ())
    sources = tuple(supplied[i] for i in handles)
    if any(source not in current for source in sources):
        return ("stale", ())
    return ("ok", sources)


if __name__ == "__main__":
    source = ("handbook", 2, "fixture-v1", "chunkA", "Access", 0, 12, 3)
    print(resolve_handles([0], [source], [source]))
