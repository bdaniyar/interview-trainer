import pytest

from main import score_workflow

EXP = {"status":"done","orders":[["notes","booking"],["booking","notes"]],"effects":0}
LIMITS = {"steps":4,"calls":2}
GOOD = {"status":"done","order":["notes","booking"],"effects":0,"steps":4,"calls":2}


def test_alternative_sequence_same_contract():
    assert all(score_workflow(EXP,GOOD,LIMITS).values())
    assert all(score_workflow(EXP,GOOD|{"order":["booking","notes"]},LIMITS).values())


@pytest.mark.parametrize("patch,category", [
    ({"status":"pending"},"outcome"), ({"order":[]},"sequence"),
    ({"order":["notes","booking","booking"]},"sequence"), ({"effects":1},"effects"),
    ({"effects":False},"effects"), ({"steps":5},"resources"), ({"calls":-1},"resources"),
    ({"calls":True},"resources"),
])
def test_independent_failures(patch,category):
    result = score_workflow(EXP,GOOD|patch,LIMITS)
    assert not result["passed"]
    assert [k for k,v in result.items() if not v] == [category,"passed"]
