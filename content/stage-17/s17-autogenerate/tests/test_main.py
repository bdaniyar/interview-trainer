from main import unsafe_operations

def test_classifies():
    operations = [
        "ADD COLUMN nickname TEXT",
        "DROP COLUMN legacy",
        "ALTER COLUMN email SET NOT NULL",
        "create index ix_user_email",
    ]
    assert unsafe_operations(operations) == ["DROP COLUMN legacy", "ALTER COLUMN email SET NOT NULL"]
def test_empty(): assert unsafe_operations([]) == []


def test_preserve_case_order_and_duplicate_markers():
    operations = ["DELETE FROM cache", "Nullable=False", "Create table x", "DELETE FROM cache"]
    assert unsafe_operations(operations) == [operations[0], operations[1], operations[3]]
