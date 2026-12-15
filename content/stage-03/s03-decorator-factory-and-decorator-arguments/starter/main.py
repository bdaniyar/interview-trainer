from functools import wraps

def retry(attempts, exceptions=(Exception,), on_retry=None):
    raise NotImplementedError


if __name__ == "__main__":
    calls = []

    def send():
        calls.append("send")
        raise TypeError("invalid message")

    try:
        submit = retry(3, (ValueError,))(send)
    except NotImplementedError:
        print("Реализуй retry. Проверь, сколько вызовов будет при TypeError.")
    else:
        try:
            submit()
        except TypeError:
            print("Вызовы до ошибки", calls)
