def orders_page(rows, status, limit=2, after=None):
    if type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError("Размер страницы вне диапазона")
    if after is not None and after[0] != status:
        raise ValueError("Изменился фильтр")

    keys = sorted((-created, key) for key, created, state in rows if state == status)
    if after is not None:
        boundary = (-after[1], after[2])
        keys = [key for key in keys if key > boundary]
    page = keys[:limit]
    cursor = None
    if len(keys) > limit:
        last_time, last_id = page[-1]
        cursor = (status, -last_time, last_id)
    return [key for _, key in page], cursor
