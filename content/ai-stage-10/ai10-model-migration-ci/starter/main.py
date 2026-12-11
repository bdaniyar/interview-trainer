def evaluate_migration(baseline, candidate, frozen, required_capabilities, max_extra_cost_micros):
    """Return the report defined in the lesson."""
    raise NotImplementedError


if __name__ == "__main__":
    from public_demo import show

    show(evaluate_migration)
