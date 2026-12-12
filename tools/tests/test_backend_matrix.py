import csv

from tools.backend_matrix import MATRIX, build_rows


def test_review_matrix_tracks_registrations_not_only_python_tasks():
    with MATRIX.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    assert rows == list(build_rows()), "Regenerate with python -m tools.backend_matrix"
    by_number = {row["number"]: row for row in rows}
    assert by_number["10.1"]["practice"] == "Самопроверка"
    assert by_number["10.2"]["practice"] == "SQL Check"
    assert by_number["10.25"]["practice"] == "Transaction Check"
    assert by_number["11.10"]["practice"] == "Сценарий A/B"
    assert by_number["11.14"]["practice"] == "Локальный Check"
    for number in ("11.6", "11.8"):
        assert by_number[number]["practice"] == "Index Check"
        assert by_number[number]["tx_scenarios"] == "indexes"
