from collections.abc import Callable, Sequence
from typing import get_args, get_origin, get_type_hints

import pytest
from main import Message, Refund, deliver


def test_declared_input_and_result_types():
    hints = get_type_hints(deliver)
    assert get_origin(hints["items"]) is Sequence
    assert get_args(hints["items"]) == (Refund,)
    assert get_origin(hints["send"]) is Callable
    assert get_args(hints["send"]) == ([Refund], str)
    assert get_origin(hints["return"]) is list
    assert get_args(hints["return"]) == (str,)


def test_general_handler_and_repeated_objects():
    calls = []

    def log(item: Message) -> str:
        calls.append(item)
        return item.code.upper()

    a, b = Refund("a"), Refund("b")
    assert deliver((), log) == []
    assert deliver((b, a, b), log) == ["B", "A", "B"]
    assert calls == [b, a, b]


def test_stop_on_first_error():
    calls = []
    error = RuntimeError("offline")

    def send(item: Refund) -> str:
        calls.append(item.code)
        if item.code == "x":
            raise error
        return "ok"

    items = [Refund("a"), Refund("x"), Refund("b")]
    with pytest.raises(RuntimeError) as caught:
        deliver(items, send)
    assert caught.value is error
    assert calls == ["a", "x"]
    assert [item.code for item in items] == ["a", "x", "b"]
