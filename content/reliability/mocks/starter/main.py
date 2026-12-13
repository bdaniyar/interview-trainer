from unittest.mock import Mock


def notify(send, address: str) -> str:
    try:
        send(address)
    except TimeoutError:
        return "retry"
    return "sent"


gateway = Mock(side_effect=TimeoutError)
status = notify(gateway, "learner@example.test")
print(status, gateway.call_count)
assert status == "retry"
gateway.assert_called_once_with("learner@example.test")
