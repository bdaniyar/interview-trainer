from main import publish


def test_first_version_and_later_gap():
    reports = {}
    assert publish(reports, "a", 0, "") is True
    assert reports == {"a": (0, "")}
    assert publish(reports, "a", 19, "next") is True
    assert reports == {"a": (19, "next")}


def test_stale_write_preserves_new_value():
    reports = {"x": (12, "ready"), "y": (1, "other")}
    assert publish(reports, "x", 2, "late") is False
    assert reports == {"x": (12, "ready"), "y": (1, "other")}


def test_one_write_per_version():
    reports = {"w": (3, "a")}
    assert publish(reports, "w", 3, "a") is False
    assert publish(reports, "w", 3, "b") is False
    assert reports == {"w": (3, "a")}


def test_keys_have_independent_versions():
    reports = {"a": (44, "high")}
    assert publish(reports, "b", 1, "low") is True
    assert publish(reports, "b", 2, "higher") is True
    assert reports == {"a": (44, "high"), "b": (2, "higher")}
