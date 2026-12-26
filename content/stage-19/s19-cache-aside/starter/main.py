def capacity(cache, hotel, room, load):
    raise NotImplementedError


if __name__ == "__main__":
    class DemoCache:
        def __init__(self):
            self.values = {}

        def get(self, key):
            return self.values.get(key)

        def set(self, key, value, ex):
            print("Запись", key, value, "на", ex, "с")
            self.values[key] = value

    def read_db(hotel, room):
        print("Источник", hotel, room)
        return {(7, 42): 0, (8, 42): 3}.get((hotel, room))

    cache = DemoCache()
    try:
        for hotel in [7, 8, 7]:
            print("Остаток", capacity(cache, hotel, 42, read_db))
    except NotImplementedError:
        print("Допиши capacity в main.py")
