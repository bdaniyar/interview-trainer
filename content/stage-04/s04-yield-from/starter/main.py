def stream_rows(pages):
    raise NotImplementedError


if __name__ == "__main__":
    def batch():
        yield 7
        yield 9
        return 2

    def export():
        count = yield from batch()
        print("строк", count)
        yield 12

    stream = export()
    print(next(stream))
    print(list(stream))

    try:
        print(list(stream_rows([[], ["ab", "ab"], [0]])))
    except NotImplementedError:
        print("Постраничный экспорт — допиши код выше и повтори Run.")
