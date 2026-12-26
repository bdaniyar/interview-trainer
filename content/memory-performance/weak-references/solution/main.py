from weakref import WeakValueDictionary


class PreviewCache:
    def __init__(self):
        self._items = WeakValueDictionary()

    def get_or_load(self, key, load):
        value = self._items.get(key)
        if value is None:
            value = load(key)
            self._items[key] = value
        return value
