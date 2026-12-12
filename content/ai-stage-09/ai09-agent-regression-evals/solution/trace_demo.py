"""A small demonstration that only compares the number of stored effects."""


def show_effect_counts() -> None:
    runs = (
        ("housekeeping", 0, ()),
        ("duplicate-notice", 1, ("notice-copy-1", "notice-copy-2")),
    )
    for name, expected, stored in runs:
        actual = len(stored)
        outcome = "ok" if actual == expected else "mismatch"
        print(f"{name}: effects={actual}/{expected} {outcome}")
