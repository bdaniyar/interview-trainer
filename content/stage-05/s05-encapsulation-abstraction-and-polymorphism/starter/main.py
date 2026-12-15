class MemoryNotifier:
    def __init__(self):
        self._messages = []

    def send(self, text):
        self._messages.append(text)

    def messages(self):
        return tuple(self._messages)

def confirm(notifier, order_id):
    notifier.send(f"Заказ {order_id} принят")

notifier = MemoryNotifier()
confirm(notifier, 12)
print(notifier.messages())
