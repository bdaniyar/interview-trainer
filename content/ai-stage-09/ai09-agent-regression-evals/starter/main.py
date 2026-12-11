"""Workspace for the regression scoring exercise."""


def score_trace(expected: dict, observed: dict) -> dict:
    raise NotImplementedError


def compare_judgments(human: str, first_order: str, reversed_order: str) -> str:
    raise NotImplementedError


if __name__ == "__main__":
    from trace_demo import show_effect_counts

    show_effect_counts()
