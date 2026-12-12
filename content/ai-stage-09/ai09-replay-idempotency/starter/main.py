def deliver(operation_key: str, payload: str, send, *, supports_key: bool) -> dict:
    raise NotImplementedError


if __name__ == "__main__":
    from demo import show
    show(deliver)
