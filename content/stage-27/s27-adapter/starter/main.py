class NotificationAdapter:
    def __init__(self, send):
        self.send = send

    def record(self, event):
        self.send({"id": event["event_id"], "booking": event["order_id"]})


received = []
adapter = NotificationAdapter(received.append)
adapter.record({"event_id": "event-42", "order_id": "booking-7"})
print(received)
assert received == [{"id": "event-42", "booking": "booking-7"}]
