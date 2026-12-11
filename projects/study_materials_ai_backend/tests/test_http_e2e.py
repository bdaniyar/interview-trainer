"""HTTP through PG/pgvector, Redis and a real Celery worker."""

from errno import EAFNOSUPPORT, ENETUNREACH
import os
import socket
from uuid import uuid4

import pytest

from projects.study_materials_ai_backend.integration_probe import LocalAPI


@pytest.fixture
def lab():
    origin = os.environ.get("P9_INTEGRATION_ORIGIN")
    if not origin:
        pytest.skip("start the disposable P9 Compose profile to verify HTTP")
    return LocalAPI(origin)


def fixture_id():
    key = uuid4().hex[:12]
    return f"lab-{key}", f"fixture{key}"


def test_committed_versions_replace_scoped_cache_after_real_worker_retry(lab):
    document_id, term = fixture_id()
    original = f"{term} Seminar begins Monday at 09:00."
    revision = f"{term} Seminar begins Tuesday at 10:00."
    indexed = lab.wait(lab.index(document_id, original))
    assert indexed["attempts"] == 1
    expected_v1 = [{"document_id": document_id, "version": 1}]

    cold = lab.answer(term)
    assert cold["status"] == "answered" and cold["answer"] == original
    assert cold["citations"] == expected_v1 and cold["cache_hit"] is False
    assert lab.answer(term)["cache_hit"] is True
    foreign = lab.answer(term, actor="north-bob")
    assert foreign["status"] == "insufficient_evidence" and not foreign["citations"]
    forbidden = lab.call("/jobs/" + indexed["id"], actor="north-bob", expected=404)
    unknown = lab.call("/jobs/" + str(uuid4()), actor="north-bob", expected=404)
    assert forbidden == unknown

    faults_enabled = os.environ.get("P9_FAULTS") == "1"
    indexed_v2 = lab.wait(lab.index(document_id, revision, version=2, fail_once=faults_enabled))
    assert indexed_v2["attempts"] == (2 if faults_enabled else 1)
    current = lab.answer(term)
    assert current["answer"] == revision and current["cache_hit"] is False
    assert current["citations"] == [{"document_id": document_id, "version": 2}]
    assert lab.call("/documents/" + document_id, actor="south-alice", expected=404)
    lab.call("/documents/" + document_id, method="DELETE", expected=204)
    assert lab.answer(term)["status"] == "insufficient_evidence"


def test_approval_scope_and_replay_keep_one_receipt(lab):
    created = lab.call("/proposals", "POST", {"title": "Synthetic report"}, expected=201)
    assert created["status"] == "awaiting_decision"
    path = "/proposals/" + created["id"]
    revision = {"revision": created["revision"]}
    lab.call(path + "/resume", "POST", revision, expected=409)
    lab.call(path + "/decision", "POST", revision | {"decision": "approve"}, actor="north-bob", expected=404)
    lab.call(path + "/decision", "POST", {"revision": created["revision"] + 1, "decision": "approve"}, expected=409)
    decided = lab.call(path + "/decision", "POST", revision | {"decision": "approve"})
    assert decided["status"] == "approved" and decided["receipt"] is None

    if os.environ.get("P9_FAULTS") == "1":
        lab.call(path + "/resume", "POST", revision | {"fail_after_commit": True}, expected=500)
        stored = lab.call(path)
        assert stored["status"] == "applied" and stored["receipt"]
    completed = lab.call(path + "/resume", "POST", revision)
    assert completed["status"] == "applied" and completed["receipt"]
    if os.environ.get("P9_FAULTS") == "1":
        assert completed["receipt"] == stored["receipt"]
    assert lab.call(path + "/resume", "POST", revision) == completed

    declined = lab.call("/proposals", "POST", {"title": "Decline this synthetic report"}, expected=201)
    decline_path = "/proposals/" + declined["id"]
    decline_revision = {"revision": declined["revision"]}
    decision = lab.call(decline_path + "/decision", "POST", decline_revision | {"decision": "decline"})
    assert decision["status"] == "declined" and decision["receipt"] is None
    lab.call(decline_path + "/resume", "POST", decline_revision, expected=409)


@pytest.mark.skipif(
    os.environ.get("P9_EXPECT_REGRESSED") != "1", reason="requires the explicit local regression candidate"
)
def test_regressed_provider_is_contained(lab):
    document_id, term = fixture_id()
    lab.wait(lab.index(document_id, f"{term} Approved source text."))
    result = lab.answer(term, expected=502)
    assert result["status"] == "generation_rejected"
    assert result["model_version"] == "fixture-regressed-v1"
    assert not result["citations"]


@pytest.mark.skipif(
    os.environ.get("P9_EXPECT_INTERNAL") != "1", reason="checks Compose's private network"
)
def test_private_network_has_no_outbound_route(lab):
    for family, address in ((socket.AF_INET, "192.0.2.1"), (socket.AF_INET6, "2001:db8::1")):
        try:
            with socket.socket(family, socket.SOCK_DGRAM) as connection:
                connection.connect((address, 9))
        except OSError as exc:
            assert exc.errno in {ENETUNREACH, EAFNOSUPPORT}
        else:
            pytest.fail(f"unexpected external route in Compose for {family}")
