def error_panel(ticks, requests, errors):
    raise NotImplementedError


if __name__ == "__main__":
    received = {30: 0, 35: 0, 40: 1, 45: 1, 50: 1}
    del received[40]
    for second in range(30, 51, 5):
        print(second, received.get(second, "нет точки"))


if __name__ == "__main__":
    try:
        print(error_panel([3, 1, 2], {1: 4, 3: 8}, {1: 0, 3: 1}))
    except NotImplementedError:
        print("Допиши задание в начале main.py")
