"""An offline permission demonstration with two fixture sessions."""


def show_owner_check() -> None:
    owner = ("owl-desk", "desk-guest")
    cases = (
        ("reference-1", ("owl-desk", "desk-guest")),
        ("reference-2", ("birch-desk", "desk-guest")),
    )
    for reference, session in cases:
        decision = "allow" if session == owner else "deny"
        print(f"{reference}: {decision}")
