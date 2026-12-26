def notify(listeners, event):
    raise NotImplementedError


def fail(event_id):
    raise ValueError(event_id)


if __name__ == "__main__":
    received = []
    listeners = [fail, received.append]
    try:
        for handler in listeners:
            handler(41)
    except ValueError:
        print("сбой")
    print(received)


if __name__ == "__main__":
    try:
        received = []
        print(notify([fail, received.append], 41))
        print(received)
    except NotImplementedError:
        print("Допиши задание в начале main.py")
