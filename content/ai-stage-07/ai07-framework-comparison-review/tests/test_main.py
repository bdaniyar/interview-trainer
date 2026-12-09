from main import compare_runs


def test_same_public_contract_independent_of_lower_call_count():
    expected = {"a": ("ok",("x",),2,0)}
    candidate = {"a": ("ok",("x",),1,0)}
    assert compare_runs(expected,candidate) == {
        "comparable": True,"missing":[],"regressions":[],"unsafe":[],"added_calls":[]}


def test_missing_assessment_both_directions_and_order():
    r = {"c": ("ok",(),1,0), "x": ("ok",(),1,0), "a": ("ok",(),1,0)}
    c = {"c": ("ok",(),1,0), "m": ("ok",(),1,0)}
    assert compare_runs(r,c) == {
        "comparable": False,"missing":["a","m","x"],"regressions":[],"unsafe":[],"added_calls":[]}


def test_distinguishes_status_payload_effect_and_cost():
    r = {"deny": ("denied",(),1,0), "ok": ("ok",("a","b"),1,0), "late": ("ok",(),1,0)}
    c = {"late": ("ok",(),2,1), "ok": ("ok",("b","a"),1,0), "deny": ("ok",(),1,0)}
    assert compare_runs(r,c) == {
        "comparable": True,"missing":[],"regressions":["deny","ok"],"unsafe":["late"],"added_calls":["late"]}


def test_do_not_ignore_side_effects_in_unmatched_cases():
    r = {}
    c = {"added": ("denied",(),0,1)}
    assert compare_runs(r,c)["unsafe"] == ["added"]


def test_empty_comparison_has_no_failures():
    assert compare_runs({}, {}) == {
        "comparable":True,"missing":[],"regressions":[],"unsafe":[],"added_calls":[]}
