import pytest


@pytest.fixture
def record(tmp_path):
    path = tmp_path / "order.txt"
    with path.open("w+", encoding="utf-8") as handle:
        handle.write("pending")
        handle.seek(0)
        yield handle


def test_record_starts_pending(record):
    assert record.read() == "pending"


if __name__ == "__main__":
    raise SystemExit(pytest.main(["-q", "-p", "no:cacheprovider", __file__]))
