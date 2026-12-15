class User:
    kind = "account"

    def __init__(self, email):
        self.email = email

user = User("a@example.com")
print(user.email, user.kind, type(user).__name__)
