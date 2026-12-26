from main import rollout


def test_exact_artifact():
    assert rollout("v27", "v2", True, True, False) == "hold"
    assert rollout("", "", True, True, True) == "hold"
    assert rollout("b", "", True, False, True) == "hold"


def test_approval_first():
    for health in (True, None, False):
        assert rollout("r5", "r5", False, health, True) == "hold"


def test_no_measurement():
    for safe in (False, True):
        assert rollout("z", "z", True, None, safe) == "wait"


def test_healthy_canary():
    for safe in (False, True):
        assert rollout("x", "x", True, True, safe) == "expand"


def test_unhealthy_canary():
    assert rollout("k9", "k9", True, False, False) == "pause"
    assert rollout("k9", "k9", True, False, True) == "rollback"
