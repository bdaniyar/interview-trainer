"""Exercise a model rollback, PostgreSQL restore and approval replay on disposable P9 data."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from uuid import uuid4

from .integration_probe import LocalAPI, OWNER


COMPOSE = Path(__file__).with_name("compose.yaml").resolve()
GOOD = "fixture-grounded-v1"
REGRESSED = "fixture-regressed-v1"
RESTORED_DB = "study_restore"


def drill(port: int, reuse_project_build: str | None = None) -> dict:
    suffix = uuid4().hex[:12]
    project = f"pythoria-p9-drill-{suffix}"
    image_prefix = reuse_project_build or project
    variables = {
        **os.environ, "P9_PORT": str(port), "P9_FAULTS": "1",
        "P9_APP_IMAGE": f"{image_prefix}-app:local", "P9_GATEWAY_IMAGE": f"{image_prefix}-gateway:local",
    }

    def compose(*args, model=GOOD, database="study", capture=False, data=None, check=True):
        return subprocess.run(
            ["docker", "compose", "-p", project, "-f", str(COMPOSE), *args],
            env=variables | {"P9_MODEL_REV": model, "P9_DB_NAME": database},
            input=data, capture_output=capture,
            check=check, timeout=300,
        )

    def assert_answer(client, query, document_id, body, version=1):
        actual = client.answer(query)
        assert actual["status"] == "answered" and actual["answer"] == body
        assert actual["citations"] == [{"document_id": document_id, "version": version}]
        assert actual["model_version"] == GOOD

    def card_count(proposal_id, database="study"):
        count = compose(
            "exec", "-T", "db", "psql", "-XAt", "-U", "study", "-d", database,
            "-v", "ON_ERROR_STOP=1", "-v", f"proposal={proposal_id}", capture=True,
            data=b"SELECT count(*) FROM p9_cards WHERE proposal_id = :'proposal';\n",
        ).stdout
        return int(count)

    try:
        if reuse_project_build is None:
            compose("build", "api", "gateway")
        compose("up", "-d", "--no-build", "--wait", "--wait-timeout", "120")
        binding = compose("port", "gateway", "8080", capture=True).stdout.decode().strip()
        assert binding == f"127.0.0.1:{port}"
        client = LocalAPI(f"http://{binding}")
        client.call("/health", actor=None)
        term, document_id = f"drill{suffix}", f"drill-{suffix}"
        private_marker = "PYTHORIA_P9_" + f"PRIVATE_fixture{suffix}"
        original = f"{term} Подготовку начинаем в 09:00. {private_marker}"
        changed = f"{term} Подготовку перенесли на 11:00."
        indexed = client.wait(client.index(document_id, original, fail_once=True))
        assert indexed["attempts"] == 2
        assert_answer(client, term, document_id, original)
        assert client.answer(term)["cache_hit"] is True

        # Check the initial containers' actual logs while both ends of the trace still exist.
        logs = compose("logs", "--no-color", "api", "worker", "gateway", capture=True).stdout.decode()
        assert all(item not in logs for item in (private_marker, document_id, indexed["id"], OWNER))
        events = []
        decoder = json.JSONDecoder()
        for line in logs.splitlines():
            offset = line.find('{"trace_id":')
            if offset >= 0:
                event, _ = decoder.raw_decode(line[offset:])
                events.append(event)
        published = {event["trace_id"] for event in events if event.get("span") == "queue.publish"}
        consumed = {event["trace_id"] for event in events if event.get("span") == "queue.consume"}
        assert published & consumed, f"no shared trace ID between {len(published)} publishes and {len(consumed)} consumes"

        proposal = client.call("/proposals", "POST", {"title": "Synthetic study report"}, expected=201)
        path = "/proposals/" + proposal["id"]
        revision = {"revision": proposal["revision"]}
        approved = client.call(path + "/decision", "POST", revision | {"decision": "approve"})
        assert approved["status"] == "approved" and approved["receipt"] is None
        assert card_count(proposal["id"]) == 0

        api_before = compose("ps", "-q", "api", capture=True).stdout.strip()
        compose("up", "-d", "--no-deps", "--force-recreate", "--wait", "api", model=REGRESSED)
        api_candidate = compose("ps", "-q", "api", capture=True).stdout.strip()
        assert api_before and api_candidate and api_before != api_candidate
        rejected = client.answer(term, expected=502)
        assert rejected["status"] == "generation_rejected" and not rejected["citations"]
        assert rejected["model_version"] == REGRESSED
        compose(
            "exec", "-T", "-e", "P9_EXPECT_REGRESSED=1", "-e", "P9_INTEGRATION_ORIGIN=http://127.0.0.1:8000",
            "api", "python", "-m", "pytest", "-o", "addopts=", "-p", "no:cacheprovider", "-q",
            "projects/study_materials_ai_backend/tests/test_http_e2e.py::test_regressed_provider_is_contained",
            model=REGRESSED,
        )
        release_gate = compose(
            "exec", "-T", "api", "python", "-m", "projects.study_materials_ai_backend.verify",
            "--origin", "http://127.0.0.1:8000", "--split", "dev",
            model=REGRESSED, capture=True, check=False,
        )
        assert release_gate.returncode == 1, "expected the retrieval gate to reject the regression"
        gate_report = json.loads(release_gate.stdout)
        assert gate_report["model_version"] == REGRESSED
        [candidate_dev] = gate_report["retrieval"]
        assert candidate_dev["hit_at_1"] == 0 and candidate_dev["failures"]
        assert all("got 502" in failure["error"] for failure in candidate_dev["failures"])
        compose("up", "-d", "--no-deps", "--force-recreate", "--wait", "api")
        api_rollback = compose("ps", "-q", "api", capture=True).stdout.strip()
        assert api_rollback and api_rollback not in {api_before, api_candidate}
        assert_answer(client, term, document_id, original)

        client.call(path + "/resume", "POST", revision, actor="north-bob", expected=404)
        client.call(path + "/resume", "POST", revision | {"fail_after_commit": True}, expected=500)
        persisted = client.call(path)
        assert persisted["status"] == "applied" and persisted["receipt"]
        assert client.call(path + "/resume", "POST", revision)["receipt"] == persisted["receipt"]
        assert card_count(proposal["id"]) == 1

        snapshot = compose(
            "exec", "-T", "db", "pg_dump", "-U", "study", "-d", "study", "-Fc", "--no-owner",
            "--no-privileges", capture=True,
        ).stdout
        assert snapshot.startswith(b"PGDMP")
        client.wait(client.index(document_id, changed, version=2))
        assert_answer(client, term, document_id, changed, version=2)
        assert client.answer(term)["cache_hit"] is True

        compose("stop", "api", "worker")
        compose("exec", "-T", "db", "createdb", "-U", "study", RESTORED_DB)
        compose(
            "exec", "-T", "db", "pg_restore", "-U", "study", "-d", RESTORED_DB,
            "--no-owner", "--no-privileges", "--single-transaction", data=snapshot,
        )
        # The disposable application's DB 0 contains cache and quota counters. The drained broker uses DB 1.
        compose("exec", "-T", "redis", "redis-cli", "-n", "0", "FLUSHDB")
        compose("up", "-d", "--no-deps", "--force-recreate", "--wait", "api", "worker", database=RESTORED_DB)
        assert_answer(client, term, document_id, original)
        client.call("/documents/" + document_id, actor="south-alice", expected=404)
        foreign = client.answer(term, actor="north-bob")
        assert foreign["status"] == "insufficient_evidence" and not foreign["citations"]
        assert client.call(path + "/resume", "POST", revision)["receipt"] == persisted["receipt"]
        assert card_count(proposal["id"], RESTORED_DB) == 1
        return {
            "binding": binding,
            "index_attempts": indexed["attempts"],
            "queue_trace_linked": True,
            "redacted_logs": True,
            "recreated_api_containers": 3,
            "regressed_model_http": 502,
            "regressed_release_gate_exit": release_gate.returncode,
            "regressed_dev_cases": candidate_dev["sample_size"],
            "restored_model": GOOD,
            "backup_sha256": hashlib.sha256(snapshot).hexdigest(),
            "restored_database": RESTORED_DB,
            "restored_document_version": 1,
            "restored_owner_boundary": True,
            "receipt_unchanged_after_restore": True,
            "cards_for_proposal_after_restore": 1,
        }
    finally:
        compose("down", "--volumes", "--remove-orphans")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=18091)
    parser.add_argument("--reuse-project-build", help="reuse the application and gateway images from this Compose project")
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("choose an unused loopback port in 1024..65535")
    if args.reuse_project_build is not None and not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", args.reuse_project_build):
        parser.error("use a valid Compose project name")
    print(json.dumps(drill(args.port, args.reuse_project_build), indent=2))


if __name__ == "__main__":
    main()
