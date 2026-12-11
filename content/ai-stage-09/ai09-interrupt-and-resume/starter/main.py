"""Implement the approval gate, then run Check."""


def apply_review(pending: dict, reviewer: str, decision: dict, *, now: int) -> dict:
    raise NotImplementedError


if __name__ == "__main__":
    from demo import show
    show(apply_review)
