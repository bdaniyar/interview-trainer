import pytest
from main import stream_rows


def test_single_pass_and_one_level():
    row = [3]
    pages = iter([[], iter([0, None, "", "abc"]), (), [row, row]])
    rows = stream_rows(pages)
    assert iter(rows) is rows
    result = list(rows)
    assert result == [0, None, "", "abc", row, row]
    assert result[-1] is result[-2] is row
    assert list(rows) == []
    assert list(stream_rows([])) == []


def test_no_prefetch_or_swallowed_error():
    actions = []
    error = RuntimeError("storage")

    def page():
        actions.append("row")
        yield "item"
        actions.append("error")
        raise error

    def pages():
        actions.append("page")
        yield page()
        actions.append("next")

    rows = stream_rows(pages())
    assert actions == []
    assert next(rows) == "item"
    assert actions == ["page", "row"]
    with pytest.raises(RuntimeError) as caught:
        next(rows)
    assert caught.value is error
    assert actions == ["page", "row", "error"]


def test_close_active_page_with_external_owner():
    events = []

    def page():
        try:
            yield 1
            yield 2
        finally:
            events.append("closed")

    active = page()
    rows = stream_rows([active])
    assert next(rows) == 1
    assert events == []
    rows.close()
    assert events == ["closed"]
