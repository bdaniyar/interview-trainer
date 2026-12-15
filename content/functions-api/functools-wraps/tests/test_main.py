import inspect

from main import traced


def traced_add():
    @traced
    def add(left: int, right: int = 1) -> int:
        """Add values."""
        return left + right

    return add


def test_two_positional_arguments():
    add = traced_add()
    assert add(2, 3) == 5


def test_keyword_argument():
    add = traced_add()
    assert add(2, right=3) == 5


def test_decorator_syntax():
    add = traced_add()
    assert add.traced is True
    assert not hasattr(add.__wrapped__, "traced")
    assert add.__name__ == "add"
    assert add.__doc__ == "Add values."
    assert add.__annotations__ == {"left": int, "right": int, "return": int}
    assert str(inspect.signature(add)) == "(left: int, right: int = 1) -> int"


def test_no_arguments_and_marker_on_wrapper_only():
    def health() -> dict:
        """Service status."""
        return {"status": "ok"}

    wrapped = traced(health)
    assert wrapped() == health() == {"status": "ok"}
    assert wrapped.traced is True
    assert not hasattr(health, "traced")
    assert wrapped.__wrapped__ is health
    assert wrapped.__name__ == health.__name__ == "health"
    assert wrapped.__doc__ == health.__doc__ == "Service status."
    assert wrapped.__annotations__ == health.__annotations__ == {"return": dict}
