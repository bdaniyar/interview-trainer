class User:
    def __init__(self, user_id, email):
        self.user_id = user_id
        self.email = email

    @staticmethod
    def normalize_email(value):
        raise NotImplementedError

    @classmethod
    def from_mapping(cls, payload):
        raise NotImplementedError


if __name__ == "__main__":
    class Admin(User):
        pass

    for email in (" A@Example.com ", "   "):
        print("Вход", repr(email))
        try:
            profile = Admin.from_mapping({"id": 9, "email": email})
            print(type(profile).__name__, profile.email)
        except NotImplementedError:
            print("Допиши методы User и повтори Run.")
            break
        except ValueError:
            print("Профиль отклонён")
