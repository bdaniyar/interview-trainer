from weakref import WeakValueDictionary


class PreviewCache:
    def get_or_load(self, key, load):
        raise NotImplementedError


if __name__ == "__main__":
    import gc
    from weakref import WeakValueDictionary

    class Preview:
        pass

    index = WeakValueDictionary()
    first = Preview()
    index["doc"] = first
    second = index["doc"]
    del first
    gc.collect()
    print("doc" in index)
    del second
    gc.collect()
    print("doc" in index)

    try:
        cache = PreviewCache()
        a = cache.get_or_load("7", lambda key: Preview())
        print(cache.get_or_load("7", lambda key: Preview()) is a)
    except NotImplementedError:
        print("Индекс превью — допиши код выше и повтори Run.")
