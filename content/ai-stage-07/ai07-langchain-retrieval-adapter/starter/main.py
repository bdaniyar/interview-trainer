def resolve_handles(handles, supplied, current):
    raise NotImplementedError


if __name__ == "__main__":
    source = ("handbook", 2, "fixture-v1", "chunkA", "Access", 0, 12, 3)
    print(resolve_handles([0], [source], [source]))
