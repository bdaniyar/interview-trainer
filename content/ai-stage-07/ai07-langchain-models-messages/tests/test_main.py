import pytest

from main import normalize_reply


def block(t):
    return {"type": "text", "text": t}


def test_text_only_in_original_order_and_unicode():
    assert normalize_reply([block("Сәлем"), {"type": "reasoning", "text": "private"}, block(" 🌍")]) == {
        "status": "completed", "text": "Сәлем 🌍", "usage": None,
    }


def test_explicit_zero_usage_and_cache():
    assert normalize_reply([block(" x ")], "stop", {"input_tokens": 0, "output_tokens": 0}) == {
        "status": "completed", "text": " x ", "usage": {"input_tokens": 0, "output_tokens": 0, "cached_tokens": None},
    }
    assert normalize_reply([block("x")], usage={"input_tokens": 3, "output_tokens": 0, "cached_tokens": 2})["usage"]["cached_tokens"] == 2


@pytest.mark.parametrize("usage", [
    {}, {"input_tokens": True, "output_tokens": 0},
    {"input_tokens": 1, "output_tokens": 0, "cached_tokens": 2},
    {"input_tokens": 1, "output_tokens": -1}, {"input_tokens": "1", "output_tokens": 2},
])
def test_bad_usage_stays_unknown(usage):
    assert normalize_reply([block("ok")], usage=usage)["usage"] is None


def test_refusal_precedes_partial_text():
    for blocks, reason in [([block("partial"), {"type": "refusal"}], "length"), ([block("partial")], "content_filter")]:
        result = normalize_reply(blocks, reason)
        assert result == {"status": "refusal", "text": None, "usage": None}


@pytest.mark.parametrize("blocks,reason", [([], None), ([block(" ")], "stop"), ([block("partial")], "length"), ([block("x")], "unknown")])
def test_incomplete_is_not_success(blocks, reason):
    assert normalize_reply(blocks, reason) == {"status": "incomplete", "text": None, "usage": None}


@pytest.mark.parametrize("blocks", [{"type": "text"}, [None], [{}], [block(1)]])
def test_invalid_blocks(blocks):
    with pytest.raises(ValueError):
        normalize_reply(blocks)
