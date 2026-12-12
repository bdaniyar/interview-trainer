from copy import deepcopy
import json

import pytest

from main import audit_restore


VERSIONS = {"image": "im-2", "schema": "schema-1", "model": "m1", "prompt": "p1", "index": "i1"}
POLICY = {"versions": VERSIONS, "deleted_ids": ["removed-4", "removed-7"]}


def restored():
    return {
        "versions": dict(VERSIONS),
        "layers": {"documents": ["current"], "chunks": ["current"], "cache": [],
                   "checkpoints": [], "traces": []},
        "checks": {"allowed_query": True, "revoked_query_denied": True,
                   "pending_job_resumed": True, "provider_failure_bounded": True},
    }


def test_all_required_restore_evidence_can_open_traffic():
    state = restored()
    prior = deepcopy((state, POLICY))

    assert audit_restore(POLICY, state) == {
        "status": "ready", "version_mismatches": [], "incomplete_layers": [],
        "stale_layers": {}, "failed_checks": [],
    }
    assert (state, POLICY) == prior


@pytest.mark.parametrize("field", tuple(VERSIONS))
def test_mismatch_in_each_pinned_version_blocks(field):
    state = restored()
    state["versions"][field] = "previous"

    outcome = audit_restore(POLICY, state)
    assert outcome["status"] == "blocked"
    assert outcome["version_mismatches"] == [field]


def test_removal_checks_all_layers_and_reports_counts_without_doc_ids():
    state = restored()
    for layer in state["layers"]:
        state["layers"][layer] = ["removed-7", "removed-7", "removed-4", "kept"]
    decision = audit_restore(POLICY, state)

    assert decision["status"] == "blocked"
    assert decision["stale_layers"] == dict.fromkeys(state["layers"], 2)
    assert "removed-" not in json.dumps(decision)


def test_observation_of_empty_layer_differs_from_missing_or_malformed_layer():
    state = restored()
    del state["layers"]["cache"]
    state["layers"]["traces"] = None
    state["layers"]["checkpoints"] = [False]
    output = audit_restore(POLICY, state)

    assert output["status"] == "blocked"
    assert output["incomplete_layers"] == ["cache", "checkpoints", "traces"]


@pytest.mark.parametrize("value", [1, "true", False, None])
def test_smoke_results_require_explicit_success(value):
    state = restored()
    state["checks"]["revoked_query_denied"] = value

    assert audit_restore(POLICY, state)["failed_checks"] == ["revoked_query_denied"]
    assert audit_restore(POLICY, state)["status"] == "blocked"


def test_inventory_after_old_backup_disallows_deleted_checkpoint_only():
    state = restored()
    state["layers"]["checkpoints"].append("removed-7")

    assert audit_restore(POLICY, state)["stale_layers"] == {"checkpoints": 1}
    assert audit_restore(POLICY, state)["status"] == "blocked"


def test_missing_metadata_and_results_fail_closed_together():
    state = {"versions": {"image": "im-2"}, "checks": False}
    outcome = audit_restore(POLICY, state)

    assert outcome["status"] == "blocked"
    assert outcome["version_mismatches"] == ["schema", "model", "prompt", "index"]
    assert len(outcome["incomplete_layers"]) == 5
    assert len(outcome["failed_checks"]) == 4


def test_invalid_trusted_policy_does_not_make_checks_optional():
    with pytest.raises(ValueError):
        audit_restore({"versions": VERSIONS, "deleted_ids": None}, restored())
