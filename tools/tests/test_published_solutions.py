"""Keep published starters, tests and reference solutions in sync."""

from tools.validate_content import validate


def test_published_solutions_pass_current_checks():
    # The negative cases in test_backend_check_contracts cover selected lessons.
    # Also exercise every reference in the validator's own isolated workspace.
    validate(run_solutions=True, strict_quality=True)
