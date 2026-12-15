from contextlib import contextmanager

@contextmanager
def resource(name):
    print("open", name)
    try:
        yield name
    except ValueError:
        print("invalid data")
        raise
    finally:
        print("close", name)

try:
    with resource("db"):
        raise ValueError("bad data")
except ValueError:
    print("caller handled error")
