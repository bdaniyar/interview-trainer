import pytest
from main import Handler


@pytest.fixture(autouse=True)
def clear_registry():
    Handler.registry.clear()
    yield
    Handler.registry.clear()


def test_registration_before_instances_and_inherited_hook():
    class Sms(Handler, topic="sms"):
        def __init__(self):
            raise AssertionError("unexpected instance")

    class SmsV2(Sms, topic="sms-v2"):
        pass

    assert Handler.registry == {"sms": Sms, "sms-v2": SmsV2}


def test_invalid_or_duplicate_topic():
    class First(Handler, topic="alpha"):
        pass

    with pytest.raises(ValueError):
        class Duplicate(Handler, topic="alpha"):
            pass

    with pytest.raises(ValueError):
        class Empty(Handler, topic=""):
            pass

    with pytest.raises(TypeError):
        class Missing(Handler):
            pass

    assert Handler.registry == {"alpha": First}


def test_chain_and_rejected_registration():
    class Versioned:
        def __init_subclass__(cls, *, version, **kwargs):
            super().__init_subclass__(**kwargs)
            cls.version = version

    class Batch(Handler, Versioned, topic="batch", version=3):
        pass

    assert Batch.version == 3
    with pytest.raises(TypeError):
        class Failed(Handler, topic="failed", typo=2):
            pass

    assert Handler.registry == {"batch": Batch}
