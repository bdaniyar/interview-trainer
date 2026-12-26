def capacity(cache, hotel, room, load):
    key = f"capacity:v1:{hotel}:{room}"
    try:
        cached = cache.get(key)
    except TimeoutError:
        return load(hotel, room)
    if cached is not None:
        return cached

    value = load(hotel, room)
    if value is not None:
        try:
            cache.set(key, value, ex=30)
        except TimeoutError:
            pass
    return value
