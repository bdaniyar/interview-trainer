"""Public feedback for Backend Python Check, separate from pytest diagnostics."""
from __future__ import annotations

import re

_TEST_NAME = re.compile(r"^\s*(?:async\s+)?def\s+(test_\w+)\s*\(", re.MULTILINE)


def backend_feedback(result: dict, tests: dict[str, str], passed: bool) -> dict:
    # Even --tb=no prints exception messages and parameter values in pytest's summary.
    # Only display function names declared in the server's own test bundle.
    declared = {name for source in tests.values() for name in _TEST_NAME.findall(source)}
    cases = []
    for index, case in enumerate(result.get("tests", []), 1):
        name, parameterized, _ = case["name"].partition("[")
        if name not in declared:
            name = f"Сценарий {index}"
        elif parameterized:
            name = f"{name} · {index}"
        cases.append({"name": name, "status": case["status"], "passed": case["passed"]})

    if result["timed_out"]:
        feedback = "Проверка превысила лимит времени. Проверь условия выхода из циклов и таймауты."
    elif passed:
        feedback = "Проверка пройдена."
    elif not cases:
        feedback = "Тесты не запустились. Проверь синтаксис, имена функций и импорты в main.py через Run."
    else:
        failed = next((c for c in cases if c["status"] in {"failed", "error"}), None)
        feedback = "Контракт проверки не выполнен."
        if failed:
            feedback += f" Первый сбой — {failed['name']}."
        if " - NotImplementedError" in result["stdout"]:
            feedback += " В заготовке осталась незавершённая часть. Проверь все ветви функции."
        else:
            feedback += " Через Run сравни результат и изменения данных с открытым примером."

    return {
        "exit_code": result["exit_code"],
        "timed_out": result["timed_out"],
        "duration_ms": result["duration_ms"],
        "tests_passed": result["tests_passed"],
        "tests_total": result["tests_total"],
        "tests": cases,
        "stdout": feedback + "\n",
        "stderr": "",
    }
