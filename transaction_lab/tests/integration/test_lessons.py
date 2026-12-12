import json
import os
from pathlib import Path
import re
import pytest
from pglast import parse_sql
from transaction_lab.control import attempt, outputs, DML_REFERENCE, BOOKING_REFERENCE

pytestmark = pytest.mark.skipif(
    os.getenv("SQL_DOCKER_TESTS") != "1", reason="Real disposable PostgreSQL required"
)
# Independent expected names, PG types and rows for the reviewed examples.
EXPECTED = json.loads(Path(__file__).with_name('lesson_expected.json').read_text())


@pytest.mark.parametrize("slug,golden", EXPECTED.items())
def test_every_transaction_lesson_sql_block_has_typed_expected_output(slug, golden):
    # Read the actual committed curated lesson.
    root = Path(__file__).resolve().parents[3] / 'content'
    path = next(root.glob("*/" + slug + "/lesson.md"))
    source = path.read_text()
    blocks = re.findall(r"```sql\n(.*?)```", source, re.S)
    assert len(blocks) == {"s10-data-modification": 3, "s11-booking-concurrency": 2}.get(slug, 1)
    if slug == "s10-data-modification":
        # The exercise continues in the same session as INSERT. The final
        # graded answer below, by contrast, must work on a clean fixture.
        continuation = blocks.pop(1)
        assert parse_sql(continuation) == parse_sql(
            "UPDATE orders SET status='review' WHERE id=11 RETURNING id,status;"
            "DELETE FROM orders WHERE id=11 RETURNING id,status;"
            "SELECT id,status FROM orders ORDER BY id;"
        )
        with attempt() as (backend, handle):
            backend.install_case(handle, "dml", "public")
            for sql, expected in (
                (blocks[0], [golden["rows"]]),
                (continuation, [[["11", "review"]], [["11", "review"]], [["10", "new"], ["20", "new"]]]),
            ):
                result = backend.execute(handle, "script", {"sql": sql})
                assert not result.get("error"), result
                actual = outputs(result["timeline"])
                assert [item["rows"] for item in actual] == expected
                for item in actual:
                    assert [c["name"] for c in item["columns"]] == golden["names"]
                    assert [c["pg_type"] for c in item["columns"]] == golden["types"]
    for i, block in enumerate(blocks):
        reference = DML_REFERENCE if slug == "s10-data-modification" else BOOKING_REFERENCE
        # Compare the complete parsed statement, including constants and predicates.
        assert parse_sql(block) == parse_sql(golden["query"] if i == 0 else reference)
        with attempt() as (backend, handle):
            backend.install_case(handle, "dml", "public")
            result = backend.execute(handle, "script", {"sql": block})
            assert not result.get("error"), result
            if golden["error"]:
                assert any(
                    e.get("sqlstate") == golden["error"] for e in result["timeline"]
                )
                assert result["before"] == result["after"]
            else:
                actual = outputs(result["timeline"])[-1]
                names, types, rows = golden["names"], golden["types"], golden["rows"]
                if i:
                    names, types, rows = (
                        (["id", "status"], ["int8", "text"], [["10", "paid"]])
                        if slug == "s10-data-modification"
                        else (
                            ["request_key", "room_id"],
                            ["text", "int8"],
                            [["REQUEST_KEY", "1"]],
                        )
                    )
                assert [c["name"] for c in actual["columns"]] == names
                assert [c["pg_type"] for c in actual["columns"]] == types
                assert actual["rows"] == rows
