"""Workspace for the state update exercise."""


def merge_events(previous: list[str], update: list[str]) -> list[str]:
    raise NotImplementedError


def run_policy_graph(topic: str, records: dict[str, dict[str, str]]) -> dict:
    raise NotImplementedError


if __name__ == "__main__":
    from trace_demo import show_trace

    show_trace()
