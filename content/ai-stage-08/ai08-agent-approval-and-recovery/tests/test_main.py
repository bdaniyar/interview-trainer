import pytest

from main import choose_next

P = {"id":"p","owner":("north","alice"),"arguments":(42,),"version":3,"expires":10}
C = P | {"allow":True}
NOW = P | {"allowed":True}


def test_explicit_consent_and_current_exact_binding():
    assert choose_next(P,C,NOW,None,9) == "execute"
    assert choose_next(P,None,NOW,None,9) == "deny"


@pytest.mark.parametrize("change",[{"owner":("south","alice")},{"arguments":(43,)},{"id":"forged"},
                                  {"version":4},{"expires":11},{"allow":1},{"allow":False}])
def test_mismatched_consent(change):
    assert choose_next(P,C|change,NOW,None,9) == "deny"


def test_expired_revoked_or_stale():
    assert choose_next(P,C,NOW,None,10) == "deny"
    assert choose_next(P,C,NOW|{"allowed":False},None,9) == "deny"
    assert choose_next(P,C,NOW|{"version":4},None,9) == "deny"


def test_reconcile_bound_effect_even_after_original_expiry_without_second_execution():
    assert choose_next(P,None,NOW|{"version":4},P,100) == "reconcile"
    assert choose_next(P,C,NOW,P|{"arguments":(43,)},9) == "deny"
    assert choose_next(P,C,NOW|{"allowed":False},P,9) == "deny"
