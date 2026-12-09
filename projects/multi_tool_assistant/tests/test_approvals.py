import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from projects.booking_assistant.contracts import Principal
from projects.multi_tool_assistant.approvals import ApprovalStore, NotPermitted, UnknownOutcome
from projects.multi_tool_assistant.workflow import Pending


ACTOR = Principal("north", "alice", frozenset({"booking:cancel"}))
BOB = Principal("north", "bob", ACTOR.scopes)
OTHER = Principal("south", "alice", ACTOR.scopes)
NO_SCOPE = Principal("north","alice",frozenset())


@pytest.fixture
def lab(tmp_path):
    path = tmp_path / "p7.sqlite3"
    clock = [100.0]
    store = ApprovalStore(path, create=True, clock=lambda:clock[0])
    store.seed(ACTOR,42)
    store.seed(ACTOR,43)
    return store, clock


def test_forgery_pending_denial_and_wrong_identity(lab):
    store, _ = lab
    proposal = store.synthesize_pending(ACTOR, Pending(42))
    for actor, identity, booking in [(ACTOR,"forged",42), (ACTOR,proposal,42), (ACTOR,proposal,43),
                                      (BOB,proposal,42), (OTHER,proposal,42), (NO_SCOPE,proposal,42)]:
        with pytest.raises(NotPermitted):
            store.execute(actor, identity, booking)
    for actor, booking in [(BOB,42),(OTHER,42),(ACTOR,43),(NO_SCOPE,42)]:
        with pytest.raises(NotPermitted):
            store.operator_decision(actor, proposal, booking, allow=True)
    with pytest.raises(NotPermitted):
        store.operator_decision(ACTOR, proposal, 42, allow="yes")
    store.operator_decision(ACTOR, proposal, 42, allow=False)
    with pytest.raises(NotPermitted):
        store.operator_decision(ACTOR, proposal, 42, allow=True)
    with pytest.raises(NotPermitted):
        store.execute(ACTOR, proposal, 42)
    assert store.reconcile(ACTOR, proposal, 42) is None
    assert store.count_effects() == 0


@pytest.mark.parametrize("mutation", ["expire", "revoke", "revoke-regrant"])
def test_execute_checks_current_expiry_revision_and_access(lab, mutation):
    store, clock = lab
    ident = store.synthesize_pending(ACTOR, Pending(42), ttl=10)
    store.operator_decision(ACTOR, ident, 42, allow=True)
    if mutation == "expire":
        clock[0] += 10
    else:
        store.set_revoked_for_fixture(ACTOR, 42, True)
        if mutation == "revoke-regrant":
            store.set_revoked_for_fixture(ACTOR, 42, False)
    with pytest.raises(NotPermitted):
        store.execute(ACTOR, ident, 42)
    assert store.count_effects() == 0


def test_reopen_unknown_commit_reconcile_not_retry(lab):
    store, clock = lab
    ident = store.synthesize_pending(ACTOR, Pending(42))
    store.operator_decision(ACTOR, ident, 42, allow=True)
    with pytest.raises(UnknownOutcome):
        store.execute(ACTOR, ident, 42, simulate_lost_reply=True)
    clock[0] += 500
    reopened = ApprovalStore(store.path, clock=lambda:clock[0])
    effect = reopened.reconcile(ACTOR, ident, 42)
    assert (effect.proposal_id, effect.booking_id, effect.version) == (ident,42,2)
    assert reopened.count_effects() == 1
    for subject, key in [(ACTOR,43),(OTHER,42),(BOB,42),(NO_SCOPE,42)]:
        with pytest.raises(NotPermitted):
            reopened.reconcile(subject, ident, key)
    with pytest.raises(NotPermitted):
        reopened.execute(ACTOR, ident, 42)
    assert reopened.reconcile(ACTOR, ident, 42) == effect
    assert reopened.count_effects() == 1


def test_concurrent_duplicate_and_alternate_proposal_one_effect(lab):
    store, _ = lab
    ids = [store.synthesize_pending(ACTOR,Pending(42)) for _ in range(2)]
    for ident in ids:
        store.operator_decision(ACTOR, ident, 42, allow=True)

    def run(ident):
        try:
            return store.execute(ACTOR, ident, 42)
        except NotPermitted:
            return None
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(run, ids*4))
    effects = [e for e in results if e]
    assert len(effects) == 1 and store.count_effects() == 1
    assert store.reconcile(ACTOR, effects[0].proposal_id, 42) == effects[0]


def test_existing_unrelated_database_is_untouched(tmp_path):
    path = tmp_path / "learner.sqlite3"
    with sqlite3.connect(path) as db:
        db.execute("create table learner(x);")
    original = path.read_bytes()
    with pytest.raises(FileExistsError):
        ApprovalStore(path, create=True)
    with pytest.raises(NotPermitted):
        ApprovalStore(path)
    assert path.read_bytes() == original
