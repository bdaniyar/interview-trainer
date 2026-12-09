from dataclasses import dataclass

@dataclass(frozen=True)
class Snapshot:
    post: bool
    intent: bool
    broker: bool

after_plain_commit = Snapshot(post=True, intent=False, broker=False)
after_commit_with_outbox = Snapshot(post=True, intent=True, broker=False)
publish_then_rollback = Snapshot(post=False, intent=False, broker=True)

def relay_can_recover(snapshot: Snapshot) -> bool:
    return snapshot.post and snapshot.intent

assert not relay_can_recover(after_plain_commit)
assert relay_can_recover(after_commit_with_outbox)
assert publish_then_rollback.broker and not publish_then_rollback.post
print("Восстановление возможно, когда после коммита сохранено намерение")
