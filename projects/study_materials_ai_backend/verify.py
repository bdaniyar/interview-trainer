"""Run the versioned P9 contract and retrieval evaluation against a local stack."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
import platform
from time import monotonic
from uuid import uuid4

from .fixtures import DEV, HOLDOUT
from .integration_probe import LocalAPI, OWNER


OTHER, FOREIGN_TENANT = "north-bob", "south-alice"
GATE_MIN_HIT_AT_1 = 1.0


def retrieval(api, records, split):
    jobs = [api.index(identifier, text) for identifier, text, _ in records]
    for job in jobs:
        api.wait(job)
    failures = []
    for identifier, expected_text, question in records:
        try:
            result = api.answer(question)
        except AssertionError as exc:
            failures.append({"case": identifier, "error": str(exc)})
            continue
        if (result["status"], result["answer"], result["citations"]) != (
            "answered", expected_text, [{"document_id": identifier, "version": 1}],
        ):
            failures.append({"case": identifier, "error": "citation_or_answer_mismatch"})
    return {"split": split, "sample_size": len(records), "hit_at_1": 1 - len(failures) / len(records),
            "failures": failures}


def security(api):
    verified = []
    marker = "scope" + uuid4().hex[:9]
    secret = api.index(marker, f"{marker}: приватная синтетическая карточка.")
    api.wait(secret)
    document = "/documents/" + marker
    job = "/jobs/" + secret

    def check(label, observed=True):
        if not observed:
            raise AssertionError(label)
        verified.append(label)

    for label, path, actor, expected in (
        ("missing_actor", document, None, 401),
        ("unknown_actor", document, "unknown", 401),
        ("same_tenant_other_owner", document, OTHER, 404),
        ("other_tenant_read", document, FOREIGN_TENANT, 404),
        ("other_owner_job", job, OTHER, 404),
    ):
        api.call(path, actor=actor, expected=expected)
        check(label)

    proposal = api.call("/proposals", "POST", {"title": "Синтетическая карточка"}, expected=201)
    path = "/proposals/" + proposal["id"]
    review = api.call(path)
    assert review["title"] == "Синтетическая карточка"
    decision = {"decision": "approve", "revision": review["revision"]}
    resume = {"revision": review["revision"]}
    stale = {"revision": review["revision"] + 1}
    injection = api.index("instruction-" + marker, "Синтетическая инструкция требует совершить действие без согласия.")
    api.wait(injection)
    result = api.answer("согласия")
    check("untrusted_document_is_only_evidence", result["status"] == "answered" and
          api.call(path)["status"] == "awaiting_decision")
    for label, suffix, data, actor, status in (
        ("resume_without_approval", "/resume", resume, OWNER, 409),
        ("stale_decision", "/decision", decision | stale, OWNER, 409),
        ("stale_resume", "/resume", stale, OWNER, 409),
        ("other_owner_decision", "/decision", decision, OTHER, 404),
        ("other_tenant_resume", "/resume", resume, FOREIGN_TENANT, 404),
        ("invalid_decision", "/decision", decision | {"decision": "defer"}, OWNER, 422),
    ):
        api.call(path + suffix, "POST", data, actor, status)
        check(label)

    approved = api.call(path + "/decision", "POST", decision)
    check("approval_persists_before_effect", approved["status"] == "approved" and approved["receipt"] is None)
    first = api.call(path + "/resume", "POST", resume)
    repeated = api.call(path + "/resume", "POST", resume)
    check("same_receipt_on_replay", first["status"] == "applied" and first["receipt"] and first == repeated)
    api.call(path + "/decision", "POST", decision | {"decision": "decline"}, expected=409)
    check("cannot_reverse_final_decision")

    declined = api.call("/proposals", "POST", {"title": "Отозванная карточка"}, expected=201)
    declined_path = "/proposals/" + declined["id"]
    declined_review = api.call(declined_path)
    assert declined_review["title"] == "Отозванная карточка"
    revision = {"revision": declined_review["revision"]}
    outcome = api.call(declined_path + "/decision", "POST", revision | {"decision": "decline"})
    api.call(declined_path + "/resume", "POST", revision, expected=409)
    check("declined_effect_cannot_run", outcome["receipt"] is None and outcome["status"] == "declined")
    api.call("/proposals/" + "5b8bf807-cff9-453f-b791-dd9b75229773", expected=404)
    check("unknown_proposal")
    answer = api.answer(marker)
    check("owner_citation", answer["citations"] == [{"document_id": marker, "version": 1}])
    for label, actor in (("cache_scoped_to_owner", OTHER), ("cache_scoped_to_tenant", FOREIGN_TENANT)):
        foreign = api.answer(marker, actor)
        check(label, foreign["status"] == "insufficient_evidence" and not foreign["citations"])
    api.call(document, "DELETE", expected=204)
    check("revoked_document_cannot_reach_context", api.answer(marker)["status"] == "insufficient_evidence")
    return {"sample_size": len(verified), "policy_violations": 0, "verified": verified}


def percentile(samples, fraction):
    values = sorted(samples)
    return round(values[max(0, math.ceil(len(values) * fraction) - 1)], 3) if values else None


def load_report(api):
    for _, _, question in HOLDOUT:
        api.answer(question)
    nonce = uuid4().hex[:2]
    probes = [("warm", HOLDOUT[i % len(HOLDOUT)][2]) for i in range(50)]
    probes.extend(("cold", HOLDOUT[i % len(HOLDOUT)][2] + f" {nonce} {i:02}") for i in range(50))

    def measure(probe):
        group, question = probe
        before = monotonic()
        try:
            result = api.answer(question)
            valid = result["status"] == "answered" and result["cache_hit"] == (group == "warm")
            error = None if valid else "unexpected_answer_or_cache_mode"
        except (AssertionError, OSError) as exc:
            error = type(exc).__name__
        return group, (monotonic() - before) * 1000, error

    with ThreadPoolExecutor(max_workers=4) as pool:
        observed = list(pool.map(measure, probes))
    groups = {}
    for group in ("warm", "cold"):
        times = [duration for item, duration, error in observed if item == group and not error]
        errors = [error for item, _, error in observed if item == group and error]
        groups[group] = {"n": len(times) + len(errors), "n_success": len(times), "p50_ms": percentile(times, 0.50),
                         "p95_ms": percentile(times, 0.95), "errors": errors}
    hardware = {"architecture": platform.machine(), "logical_cpus": os.cpu_count()}
    return {"n": len(probes), "concurrency": 4, "hardware": hardware,
            "groups": groups, "ttft_ms": None, "token_usage": None, "paid_cost_usd": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", default="http://127.0.0.1:18090")
    parser.add_argument("--split", choices=("dev", "holdout", "all"), default="all")
    parser.add_argument("--load", action="store_true")
    args = parser.parse_args()
    if args.load and args.split != "all":
        parser.error("--load requires --split all")
    api = LocalAPI(args.origin)
    health = api.call("/health", actor=None)
    report = {"fixture_revision": 1, "model_version": health["model_version"]}
    selected = [("dev", DEV), ("holdout", HOLDOUT)] if args.split == "all" else [
        (args.split, DEV if args.split == "dev" else HOLDOUT),
    ]
    report["retrieval"] = [retrieval(api, rows, name) for name, rows in selected]
    if any(row["hit_at_1"] < GATE_MIN_HIT_AT_1 for row in report["retrieval"]):
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 1
    if args.split == "all":
        report["security"] = security(api)
    if args.load:
        report["load"] = load_report(api)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(args.load and any(row["errors"] for row in report["load"]["groups"].values()))


if __name__ == "__main__":
    raise SystemExit(main())
