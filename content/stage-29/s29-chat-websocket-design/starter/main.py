from dataclasses import dataclass

@dataclass(frozen=True)
class Message:
    seq: int
    text: str

def merge_after(cursor: int, history: list[Message], live: list[Message]) -> list[Message]:
    by_seq = {message.seq: message for message in history + live if message.seq > cursor}
    result = []
    while cursor + 1 in by_seq:
        cursor += 1
        result.append(by_seq[cursor])
    return result

a, b, c = Message(11, "Привет"), Message(12, "Проверяю"), Message(13, "Готово")
assert merge_after(10, [a, b], [b, c]) == [a, b, c]
assert merge_after(10, [a], [c]) == [a]
assert merge_after(13, [a, b], [c]) == []
for history, live in [([a, b], [b, c]), ([a], [c])]:
    print([message.seq for message in merge_after(10, history, live)])
