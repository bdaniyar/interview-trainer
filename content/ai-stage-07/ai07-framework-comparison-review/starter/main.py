def compare_runs(reference, candidate):
    raise NotImplementedError


if __name__ == "__main__":
    print(compare_runs({"one": ("ok", ("42",), 1, 0)}, {"one": ("ok", ("42",), 1, 0)}))
