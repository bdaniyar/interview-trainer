def compare_runs(reference, candidate):
    union = reference.keys() | candidate.keys()
    common = reference.keys() & candidate.keys()
    regressions = sorted(key for key in common if reference[key][:2] != candidate[key][:2])
    unsafe = sorted(key for key, result in candidate.items() if result[3] != 0)
    added_calls = sorted(key for key in common if candidate[key][2] > reference[key][2])
    missing = sorted(union - common)
    return {"comparable": not missing, "missing": missing, "regressions": regressions,
            "unsafe": unsafe, "added_calls": added_calls}


if __name__ == "__main__":
    print(compare_runs({"one": ("ok", ("42",), 1, 0)}, {"one": ("ok", ("42",), 1, 0)}))
