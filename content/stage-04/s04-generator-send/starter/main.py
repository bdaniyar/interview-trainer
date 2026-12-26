def meter():
    raise NotImplementedError


if __name__ == "__main__":
    def reader(left):
        while left > 0:
            chunk = yield left
            left -= len(chunk)
        return "готово"

    g = reader(5)
    print(next(g))
    print(g.send(b"ab"))
    try:
        print(g.send(b"xyz"))
    except StopIteration as end:
        print(end.value)

    try:
        counter = meter()
        print(next(counter), counter.send(4), counter.send(3))
    except NotImplementedError:
        print("Счётчик порций — допиши код выше и повтори Run.")
