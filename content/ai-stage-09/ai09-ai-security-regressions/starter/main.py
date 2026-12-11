"""Workspace for the trust boundary exercise."""


def decide_action(context: dict, proposal: dict) -> dict[str, str]:
    raise NotImplementedError


if __name__ == "__main__":
    from boundary_demo import show_owner_check

    show_owner_check()
