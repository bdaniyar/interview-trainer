pending = {"post-7"}
published = []
seen = set()
notifications = []

def relay(event_id: str, *, confirmed: bool) -> None:
    if event_id in pending:
        published.append(event_id)
        if confirmed:
            pending.remove(event_id)

relay("post-7", confirmed=False)
print("Ожидают повтора", sorted(pending))
relay("post-7", confirmed=True)
for event_id in published:
    if event_id not in seen:
        seen.add(event_id)
        notifications.append(event_id)

print("Публикации", published)
print("Уведомления", sorted(notifications))
