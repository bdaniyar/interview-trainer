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
def confirmed_after(cursor: int, saved: list[int], live: list[int]) -> list[int]:
    pending = set(saved) | set(live)
    confirmed = []
    while cursor + 1 in pending:
        cursor += 1
        confirmed.append(cursor)
    return confirmed

print([seq for seq, _ in delivered], [seq for seq, _ in restored])
print(confirmed_after(4, [5, 6], [6, 8]))
