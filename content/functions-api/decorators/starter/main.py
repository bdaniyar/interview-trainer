from functools import wraps

def require_role(role):
    raise NotImplementedError


if __name__ == "__main__":
    class User:
        def __init__(self, role):
            self.roles = {role}

    def save(user, title):
        print("Запись", title)
        return title

    try:
        publish = require_role("editor")(save)
    except NotImplementedError:
        print("Допиши require_role. Сравни вызовы для reader и editor.")
    else:
        for role in ("reader", "editor"):
            print("Роль", role)
            try:
                publish(User(role), "Заметка")
            except PermissionError:
                print("Отказ")
