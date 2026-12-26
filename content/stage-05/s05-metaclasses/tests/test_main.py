from main import make_model


def test_new_class_each_time():
    a = make_model("Line", object, "lines")
    b = make_model("Line", object, "lines")
    assert isinstance(a, type) and isinstance(b, type)
    assert a is not b
    assert a.__bases__ == b.__bases__ == (object,)
    assert a.__name__ == b.__name__ == "Line"
    assert a.table == b.table == "lines"


def test_table_visible_during_hook_and_base_unchanged():
    seen = []

    class Base:
        table = "default"

        def __init_subclass__(cls):
            seen.append((cls, cls.table))

        def __init__(self):
            raise AssertionError("unexpected instance")

    model = make_model("Order", Base, "orders")
    assert seen == [(model, "orders")]
    assert model.__name__ == "Order"
    assert model.__bases__ == (Base,)
    assert model.table == "orders"
    assert Base.table == "default"


def test_inherit_metaclass():
    class Meta(type):
        pass

    class Record(metaclass=Meta):
        pass

    model = make_model("User", Record, "users")
    assert type(model) is Meta
    assert model.__bases__ == (Record,)
    assert model.table == "users"
