"""Exercise the published infrastructure contracts with common implementation mistakes."""
import pytest

from backend.app.content import content_repo
from tools.tests.test_backend_check_contracts import failed_checks


@pytest.mark.parametrize(("slug", "before", "after", "failure"), [
    ('s21-cmd-vs-entrypoint', 'entrypoint + (override or cmd)',
     'entrypoint + cmd + override', 'test_replace_all_defaults_and_keep_word_boundaries'),
    ('s24-cd-basics', 'if health is None:',
     'if not health:', 'test_unhealthy_canary'),
    ('s25-structured-logs', 'return json.dumps(event)',
     'return json.dumps({**record, **event})', 'test_allowlist_and_original_record'),
    ('s25-prometheus-basics', 'value <= bound',
     'value < bound', 'test_inclusive_boundaries_and_repeated_values'),
    ('s25-grafana-basics', 'tick not in errors',
     'not errors.get(tick)', 'test_no_traffic_and_zero_errors'),
    ('s25-sentry-basics', 'item["time"] < end',
     'item["time"] <= end', 'test_window_edges'),
    ('s26-admin', 'obj.editor_id == user.pk and obj.state',
     'obj.state', 'test_assigned_editor_only'),
])
def test_infrastructure_contracts(slug, before, after, failure):
    solution = content_repo.solution_files(slug)["main.py"]
    assert not failed_checks(slug, solution)
    assert failed_checks(slug, content_repo.starter_files(slug)["main.py"])
    assert solution.count(before) == 1
    assert failure in failed_checks(slug, solution.replace(before, after))
