history: list[tuple[int, str]] = []
delivered: list[tuple[int, str]] = []

def send(seq: int, text: str, *, subscriber_online: bool) -> None:
    event = (seq, text)
    history.append(event)
    if subscriber_online:
        delivered.append(event)

send(1, "первое", subscriber_online=False)
send(2, "второе", subscriber_online=True)
assert delivered == [(2, "второе")]
restored = [event for event in history if event[0] > 0]
assert restored == [(1, "первое"), (2, "второе")]
print([seq for seq, _ in delivered], [seq for seq, _ in restored])
