def update_invite(client, key, text, renew):
    raise NotImplementedError


if __name__ == "__main__":
    class Demo:
        def __init__(self):
            self.data = {"invite:4": ("old", 45)}

        def set(self, key, value, *, xx=False, keepttl=False, ex=None):
            if xx and key not in self.data:
                return None
            if keepttl and ex is not None:
                raise ValueError("Выбери одно правило срока")
            old = self.data.get(key, (None, None))[1]
            self.data[key] = (value, old if keepttl else ex)
            return True

    client = Demo()
    try:
        print(update_invite(client, "invite:4", "edit", False), client.data)
        print(update_invite(client, "invite:4", "new", True), client.data)
        print(update_invite(client, "invite:8", "lost", True), client.data)
    except NotImplementedError:
        print("Допиши update_invite в main.py")
