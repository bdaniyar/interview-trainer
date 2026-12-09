class RecordingSender:
    def __init__(self):
        self.messages = []

    def send(self, address):
        self.messages.append(address)


class RegistrationService:
    def __init__(self, sender):
        self.sender = sender

    def register(self, email):
        self.sender.send(email)


sender = RecordingSender()
RegistrationService(sender).register("student@example.com")
print(sender.messages)
