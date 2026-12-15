"""Run published Checks against the reference and a plausible near miss."""
import pytest

from backend.app.content import content_repo
from runner.app.main import ExecutionRequest, execute_local


def failed_checks(slug, source):
    result = execute_local(ExecutionRequest(
        mode="check",
        files={"main.py": source},
        tests=content_repo.hidden_tests(slug),
        command=["pytest", "-v", "--tb=short", "-p", "no:cacheprovider", "tests"],
    ))
    failures = {case["name"] for case in result["tests"] if case["status"] == "failed"}
    assert result["tests_total"] > 0, result
    assert result["exit_code"] == (1 if failures else 0), result
    return failures


@pytest.mark.parametrize(("slug", "before", "after", "expected_failure"), [
    ("s01-truthiness", "isinstance(value, int)", "isinstance(value, (int, float))",
     "test_fraction_inside_bounds_is_not_an_integer"),
    ("s01-truthiness", "return default", "return default or 20", "test_explicit_zero_default"),
    ("s02-dict", 'record["id"]', 'record.pop("id")', "test_preserves_input_records"),
    ("s02-set-and-frozenset", "scope.strip().lower()", 'scope.replace(" ", "").lower()',
     "test_internal_spaces_distinguish_scopes"),
    ("s02-comprehensions", 'user.get("email", "").strip()', 'user.get("email", "")',
     "test_ignore_blank_address_between_valid_ones"),
    ("s02-sorting", 'event["created_at"], reverse=True', '(-event["created_at"], event["id"])',
     "test_ties_keep_input_order_not_id_order"),
    ("positional-only", "limit=20, offset=0", "limit=10, offset=1", "test_default_page"),
    ("decorators", "if role not in user.roles:",
     "if role not in user.roles:\n                function(user, *args, **kwargs)",
     "test_denial_precedes_side_effect"),
    ("s03-decorator-factory-and-decorator-arguments", "except exceptions:", "except Exception:",
     "test_unlisted_error_does_not_repeat_work"),
    ("s04-try-except-else-finally", "from exc", "from None", "test_retains_conversion_cause"),
    ("s05-classmethod-and-staticmethod", "user_id <= 0 or not email", "user_id == 0",
     "test_negative_id_and_blank_email"),
    ("s02-dict", "if key in result:", "if result and next(reversed(result)) == key:",
     "test_duplicate_after_a_different_id"),
    ("s02-set-and-frozenset", "scope.strip().lower()", 'scope.strip(" ").lower()',
     "test_strip_whitespace_at_edges_only"),
    ("s02-comprehensions", "def active_emails(users):",
     "def active_emails(users):\n    return list(dict.fromkeys(filtered(users)))\n\ndef filtered(users):",
     "test_one_address_per_active_user"),
    ("s02-sorting", "return sorted(", 'return [{"id": e["id"]} for e in ordered(events)]\n\n'
     'def ordered(events):\n    return sorted(', "test_preserves_complete_events"),
    ("positional-only", '"resource": resource', '"resource": "users"',
     "test_other_resources_and_inclusive_limits"),
    ("positional-only", "1 <= limit <= 100", "1 <= limit", "test_invalid_page_boundaries"),
    ("positional-only", " or offset < 0", "", "test_invalid_page_boundaries"),
    ("positional-only", "not resource or ", "", "test_invalid_page_boundaries"),
    ("decorators", "if role not in user.roles:", 'if not (user.roles & {"admin", "editor"}):',
     "test_required_roles_are_not_interchangeable"),
    ("decorators", "function(user, *args, **kwargs)", "function(user, *args)",
     "test_forwards_user_and_keyword_argument"),
    ("s03-decorator-factory-and-decorator-arguments", "attempts < 1", "attempts < 0",
     "test_rejects_nonpositive_attempts_at_creation"),
    ("s03-decorator-factory-and-decorator-arguments", "if attempt == attempts:",
     "if attempt == attempts:\n                        if on_retry: on_retry(attempt)",
     "test_no_retry_callback_after_last_failure"),
    ("s03-decorator-factory-and-decorator-arguments", "function(*args, **kwargs)", "function(*args)",
     "test_preserves_arguments_on_retry"),
    ("s04-try-except-else-finally", 'value is None or value == ""', "not value", "test_integer_zero_is_present"),
    ("s04-try-except-else-finally", "value is None", "value is None or value is False", "test_false_is_not_missing"),
    ("s05-classmethod-and-staticmethod", "    @staticmethod\n", "", "test_normalization_through_instance"),
    ("s02-dict", "if key in result:", "if record in result.values():", "test_duplicate_after_a_different_id"),
    ("s02-set-and-frozenset", "scope.strip().lower()", '" ".join(scope.lower().split())',
     "test_internal_spaces_distinguish_scopes"),
    ("s02-comprehensions", "for user in users",
     'for user in {row.get("email"): row for row in users}.values()', "test_one_address_per_active_user"),
    ("s02-sorting", "return sorted", "if len(events) < 2: return events\n    return sorted",
     "test_short_inputs_also_get_a_new_list"),
    ("positional-only", "not 1 <= limit <= 100", "limit == 0 or limit > 100", "test_invalid_page_boundaries"),
    ("positional-only", "not 1 <= limit <= 100", "not 0 < limit <= 100", "test_invalid_page_boundaries"),
    ("decorators", "role not in user.roles", "user.roles != {role}", "test_additional_role_does_not_cancel_admin_access"),
    ("s03-decorator-factory-and-decorator-arguments", "except exceptions:", "except ValueError:",
     "test_retries_type_error_by_default_and_when_explicit"),
    ("s03-decorator-factory-and-decorator-arguments", "exceptions=(Exception,)", "exceptions=()",
     "test_retries_type_error_by_default_and_when_explicit"),
    ("s04-try-except-else-finally", "return int(value)",
     "return (int(value) or None) if isinstance(value, str) else int(value)", "test_integer_zero_is_present"),
    ("s05-classmethod-and-staticmethod", "@staticmethod\n    def normalize_email(value):",
     "@classmethod\n    def normalize_email(cls, value):", "test_normalizer_is_static"),
])
def test_check_distinguishes_contract_violation(slug, before, after, expected_failure):
    reference = content_repo.solution_files(slug)["main.py"]
    assert not failed_checks(slug, reference)
    assert reference.count(before) == 1, "Update the example for the current reference"
    assert expected_failure in failed_checks(slug, reference.replace(before, after))


@pytest.mark.parametrize(("slug", "before", "after"), [
    ("s02-dict", "if key in result:", "if key in result.keys():"),
    ("s02-set-and-frozenset", "scope.strip().lower()", "scope.lower().strip()"),
    ("s02-comprehensions", 'user["email"].strip().lower()', 'user["email"].lower().strip()'),
    ("s02-sorting", 'event["created_at"], reverse=True', '-event["created_at"]'),
    ("positional-only", "not 1 <= limit <= 100", "limit < 1 or limit > 100"),
    ("decorators", "role not in user.roles", "not any(r == role for r in user.roles)"),
    ("s03-decorator-factory-and-decorator-arguments", "if attempt == attempts:", "if attempt >= attempts:"),
    ("s04-try-except-else-finally", "raise ValueError(\"invalid integer\") from exc",
     'error = ValueError("invalid integer")\n        error.__cause__ = exc\n        raise error'),
    ("s05-classmethod-and-staticmethod", "    @staticmethod\n    def normalize_email(value):\n"
     "        return value.strip().lower()", "    normalize_email = staticmethod(lambda value: value.lower().strip())"),
])
def test_check_accepts_an_alternative(slug, before, after):
    source = content_repo.solution_files(slug)["main.py"]
    assert source.count(before) == 1
    assert not failed_checks(slug, source.replace(before, after))


@pytest.mark.parametrize(("slug", "observed"), [
    ("s02-dict", "После"),
    ("s02-set-and-frozenset", "['view reports', 'viewreports']"),
    ("s02-comprehensions", "['c@x.io', 'b@x.io']"),
    ("s02-sorting", "По времени"),
    ("positional-only", "'limit': 20"),
    ("decorators", "Роль reader\nОтказ\nРоль editor\nЗапись Заметка"),
    ("s03-decorator-factory-and-decorator-arguments", "Вызовы до ошибки ['send']"),
    ("s04-try-except-else-finally", "причина ValueError"),
    ("s05-classmethod-and-staticmethod", "Admin a@example.com\nВход '   '\nПрофиль отклонён"),
    ("dataclasses", "5 5 отклонено\n5 4 отклонено"),
])
def test_starter_runs_without_solving_and_demo_survives_check_import(slug, observed):
    starter = content_repo.starter_files(slug)["main.py"]
    guard = 'if __name__ == "__main__":'
    demo = guard + starter.split(guard, 1)[1]
    solved = content_repo.solution_files(slug)["main.py"] + "\n" + demo
    for source in (starter, solved):
        result = execute_local(ExecutionRequest(
            mode="run", files={"main.py": source}, command=["python", "main.py"],
        ))
        assert result["exit_code"] == 0 and result["stdout"].strip(), result
        assert (observed in result["stdout"]) == (source == solved)
    assert failed_checks(slug, starter)
    assert not failed_checks(slug, solved)
