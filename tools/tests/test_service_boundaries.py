"""Exercise unmodified starters and behavioral Checks for the Backend roadmap."""
import re

import pytest

from backend.app.content import content_repo
from runner.app.main import ExecutionRequest, execute_local


@pytest.mark.parametrize("slug", [
    "process-pool",
    "s09-shared-state-and-synchronization",
    "s12-tcp-vs-udp",
    "s14-repository-pattern",
    "s19-distributed-locks",
    "s27-solid-basics",
    "s27-strategy",
    "s27-factory",
    "s27-observer-pub-sub",
    "s30-cloud-concepts",
    "s30-one-simple-deployment-mental-model",
    "s30-nginx-plus-fastapi",
    "s30-kubernetes",
    "s30-terraform",
])
def test_demo_is_runnable_and_output_stays_folded(slug):
    demo = content_repo.lesson(slug)["markdown"].split("## Примеры кода\n", 1)[1].split("\n## ", 1)[0]
    public, answer = demo.split("<details>", 1)
    example = re.search(r"```python\n(.*?)```", public, re.S).group(1)
    expected = re.search(r"```text\n(.*?)```", answer.split("</details>")[0], re.S).group(1)
    files = content_repo.starter_files(slug)
    assert example in files["main.py"]
    result = execute_local(ExecutionRequest(mode="run", files=files, command=["python", "main.py"]))
    assert result["exit_code"] == 0, result
    assert result["stdout"].startswith(expected)


def failed_cases(slug, source):
    result = execute_local(ExecutionRequest(
        mode="check",
        files={"main.py": source},
        tests=content_repo.hidden_tests(slug),
        command=["pytest", "-v", "--tb=short", "-p", "no:cacheprovider", "tests"],
    ))
    failed = {t["name"] for t in result["tests"] if t["status"] == "failed"}
    assert result["tests_total"] > 0 and result["exit_code"] == int(bool(failed)), result
    assert result["tests_passed"] + len(failed) == result["tests_total"], result
    return failed


@pytest.mark.parametrize(("slug", "original", "defect", "case"), [
    ("process-pool",
     "pending = [pool.submit(worker, item) for item in items]",
     "return [pool.submit(worker, item).result() for item in items]",
     "test_submit_entire_batch_before_waiting"),
    ("s09-shared-state-and-synchronization",
     'with guard:\n        if stock["left"] < amount:\n            return False',
     'if stock["left"] < amount:\n        return False\n    with guard:',
     "test_one_atomic_step"),
    ("s12-tcp-vs-udp", "return messages, rest", "return list(filter(None, messages)), rest",
     "test_empty_frames_are_messages"),
    ("s14-repository-pattern", "account = :account AND ", "", "test_no_cross_account_result"),
    ("s19-distributed-locks", "fence <=", "fence <", "test_one_write_per_version"),
    ("s27-strategy", 'delay >=',
     'delay >', "test_equal_or_longer_uses_up_all_time"),
    ("s27-factory", 'build = builders[channel]',
     'return builders[channel](timeout)', "test_key_error_from_builder_survives"),
    ("s27-observer-pub-sub", 'enumerate(tuple(listeners))',
     'enumerate(listeners)', "test_registration_changes_only_affect_next_event"),
    ("s30-one-simple-deployment-mental-model", 'if not any(column[1] == "note" for column in columns):',
     'if columns:', "test_repeat_preserves_new_writer_data"),
    ("s30-kubernetes", 'and all(',
     'and any(', "test_all_constraints_and_stable_order"),
    ("s30-terraform", '"delete" in item["change"]["actions"]',
     '"delete" == item["change"]["actions"][0]', "test_direct_and_both_replacement_orders"),
])
def test_contract_with_incomplete_reference_and_near_miss(slug, original, defect, case):
    assert failed_cases(slug, content_repo.starter_files(slug)["main.py"])
    source = content_repo.solution_files(slug)["main.py"]
    assert not failed_cases(slug, source)
    assert source.count(original) == 1
    assert case in failed_cases(slug, source.replace(original, defect))


def test_explicit_lock_and_finally_are_equivalent_to_a_context_manager():
    assert not failed_cases("s09-shared-state-and-synchronization", """
def take(stock, guard, amount):
    guard.acquire(blocking=True)
    try:
        if amount > stock["left"]:
            return False
        stock["left"] -= amount
        return True
    finally:
        guard.release()
""")
